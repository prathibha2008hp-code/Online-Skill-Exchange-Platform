"""Exchange request HTTP endpoints (`/api/requests*`)."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_current_user, jwt_required

from app.schemas.request_schema import (
    serialize_exchange_request,
    validate_create_request_payload,
    validate_status_filter,
    validate_update_request_status_payload,
)
from app.services.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.services.request_service import (
    create_exchange_request,
    get_user_request_by_id,
    list_user_requests,
    update_exchange_request_status,
)

requests_bp = Blueprint("requests", __name__, url_prefix="/api/requests")


@requests_bp.post("")
@jwt_required()
def post_request():
    """Create a new skill exchange request from the authenticated user."""
    user = get_current_user()
    payload = request.get_json(silent=True)
    cleaned, errors = validate_create_request_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    try:
        exchange_req = create_exchange_request(
            user.id,
            receiver_id=cleaned["receiver_id"],
            offered_skill_id=cleaned["offered_skill_id"],
            requested_skill_id=cleaned["requested_skill_id"],
            message=cleaned["message"],
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return (
        jsonify(
            {
                "message": "Exchange request created.",
                "request": serialize_exchange_request(exchange_req),
            }
        ),
        201,
    )


@requests_bp.get("")
@jwt_required()
def get_requests():
    """List incoming and outgoing exchange requests for the authenticated user."""
    user = get_current_user()
    try:
        status_filter = validate_status_filter(request.args.get("status"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    incoming, outgoing = list_user_requests(user.id, status_filter=status_filter)
    return (
        jsonify(
            {
                "incoming": [serialize_exchange_request(item) for item in incoming],
                "outgoing": [serialize_exchange_request(item) for item in outgoing],
            }
        ),
        200,
    )


@requests_bp.get("/<int:request_id>")
@jwt_required()
def get_request_detail(request_id: int):
    """Return a single exchange request if the user is sender or receiver."""
    user = get_current_user()
    try:
        exchange_req = get_user_request_by_id(user.id, request_id)
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ForbiddenError as exc:
        return jsonify({"error": str(exc)}), 403

    return jsonify({"request": serialize_exchange_request(exchange_req)}), 200


@requests_bp.patch("/<int:request_id>")
@jwt_required()
def patch_request(request_id: int):
    """Update a pending exchange request status according to participant roles."""
    user = get_current_user()
    payload = request.get_json(silent=True)
    target_status, errors = validate_update_request_status_payload(payload)
    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    try:
        exchange_req = update_exchange_request_status(user.id, request_id, target_status)
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ForbiddenError as exc:
        return jsonify({"error": str(exc)}), 403
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return (
        jsonify(
            {
                "message": f"Exchange request {target_status}.",
                "request": serialize_exchange_request(exchange_req),
            }
        ),
        200,
    )
