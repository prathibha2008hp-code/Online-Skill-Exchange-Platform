"""Exchange request business logic, ownership checks, and status transitions."""

from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import ExchangeRequest, Skill, User, UserOfferedSkill
from app.services.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.services.notification_service import create_notification


def _request_query_with_relations():
    """Build an ExchangeRequest query preloading sender, receiver, and skills."""
    return db.select(ExchangeRequest).options(
        joinedload(ExchangeRequest.sender),
        joinedload(ExchangeRequest.receiver),
        joinedload(ExchangeRequest.offered_skill),
        joinedload(ExchangeRequest.requested_skill),
    )


def create_exchange_request(
    sender_id: int,
    *,
    receiver_id: int,
    offered_skill_id: int,
    requested_skill_id: int,
    message: str = "",
) -> ExchangeRequest:
    """Create a pending exchange request after validating users and skill ownership."""
    if sender_id == receiver_id:
        raise ValidationError("You cannot send an exchange request to yourself.")

    receiver = db.session.get(User, receiver_id)
    if receiver is None:
        raise NotFoundError("Receiver not found.")

    offered_skill = db.session.get(Skill, offered_skill_id)
    if offered_skill is None:
        raise NotFoundError("Offered skill not found.")

    requested_skill = db.session.get(Skill, requested_skill_id)
    if requested_skill is None:
        raise NotFoundError("Requested skill not found.")

    sender_owns = db.session.scalar(
        db.select(UserOfferedSkill.id).filter_by(
            user_id=sender_id,
            skill_id=offered_skill_id,
        )
    )
    if sender_owns is None:
        raise ValidationError("You can only offer a skill from your offered skills.")

    receiver_owns = db.session.scalar(
        db.select(UserOfferedSkill.id).filter_by(
            user_id=receiver_id,
            skill_id=requested_skill_id,
        )
    )
    if receiver_owns is None:
        raise ValidationError("The receiver does not offer the requested skill.")

    duplicate = db.session.scalar(
        db.select(ExchangeRequest.id).filter_by(
            sender_id=sender_id,
            receiver_id=receiver_id,
            offered_skill_id=offered_skill_id,
            requested_skill_id=requested_skill_id,
            status="pending",
        )
    )
    if duplicate is not None:
        raise ConflictError("A matching pending exchange request already exists.")

    sender = db.session.get(User, sender_id)
    req = ExchangeRequest(
        sender_id=sender_id,
        receiver_id=receiver_id,
        offered_skill_id=offered_skill_id,
        requested_skill_id=requested_skill_id,
        message=message,
        status="pending",
    )
    db.session.add(req)
    try:
        db.session.flush()
        sender_name = sender.name if sender else "A student"
        create_notification(
            receiver_id,
            f"{sender_name} sent you an exchange request.",
            kind="request",
            request_id=req.id,
            commit=False,
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return db.session.scalar(_request_query_with_relations().filter_by(id=req.id))


def list_user_requests(
    user_id: int,
    status_filter: str | None = None,
) -> tuple[list[ExchangeRequest], list[ExchangeRequest]]:
    """Return incoming and outgoing requests for a user, optionally filtered by status."""
    incoming_stmt = _request_query_with_relations().filter(
        ExchangeRequest.receiver_id == user_id
    )
    outgoing_stmt = _request_query_with_relations().filter(
        ExchangeRequest.sender_id == user_id
    )

    if status_filter:
        incoming_stmt = incoming_stmt.filter(ExchangeRequest.status == status_filter)
        outgoing_stmt = outgoing_stmt.filter(ExchangeRequest.status == status_filter)

    incoming_stmt = incoming_stmt.order_by(
        ExchangeRequest.created_at.desc(), ExchangeRequest.id.desc()
    )
    outgoing_stmt = outgoing_stmt.order_by(
        ExchangeRequest.created_at.desc(), ExchangeRequest.id.desc()
    )

    incoming = list(db.session.scalars(incoming_stmt).all())
    outgoing = list(db.session.scalars(outgoing_stmt).all())
    return incoming, outgoing


def get_user_request_by_id(user_id: int, request_id: int) -> ExchangeRequest:
    """Fetch a single exchange request if the user is the sender or receiver."""
    req = db.session.scalar(_request_query_with_relations().filter_by(id=request_id))
    if req is None:
        raise NotFoundError("Exchange request not found.")
    if user_id not in (req.sender_id, req.receiver_id):
        raise ForbiddenError("You are not authorized to access this exchange request.")
    return req


def update_exchange_request_status(
    user_id: int,
    request_id: int,
    target_status: str,
) -> ExchangeRequest:
    """Transition a pending exchange request with strict participant role checks."""
    req = db.session.scalar(_request_query_with_relations().filter_by(id=request_id))
    if req is None:
        raise NotFoundError("Exchange request not found.")

    if user_id not in (req.sender_id, req.receiver_id):
        raise ForbiddenError("You are not authorized to modify this exchange request.")

    if req.status != "pending":
        raise ConflictError(f"Cannot change status of an already {req.status} request.")

    if target_status in ("accepted", "rejected") and user_id != req.receiver_id:
        raise ForbiddenError("Only the receiver can accept or reject this request.")

    if target_status == "cancelled" and user_id != req.sender_id:
        raise ForbiddenError("Only the sender can cancel this request.")

    req.status = target_status
    try:
        if target_status == "accepted":
            create_notification(
                req.sender_id,
                f"{req.receiver.name} accepted your exchange request.",
                kind="accepted",
                request_id=req.id,
                commit=False,
            )
        elif target_status == "rejected":
            create_notification(
                req.sender_id,
                f"{req.receiver.name} declined the exchange request.",
                kind="update",
                request_id=req.id,
                commit=False,
            )
        elif target_status == "cancelled":
            create_notification(
                req.receiver_id,
                f"{req.sender.name} cancelled the exchange request.",
                kind="update",
                request_id=req.id,
                commit=False,
            )
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return req
