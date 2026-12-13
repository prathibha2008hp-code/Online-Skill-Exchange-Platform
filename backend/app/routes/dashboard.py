"""Dashboard aggregation HTTP endpoint (`/api/dashboard`)."""

from flask import Blueprint, jsonify
from flask_jwt_extended import get_current_user, jwt_required

from app.schemas.notification_schema import serialize_notification
from app.schemas.profile_schema import serialize_profile, serialize_public_profile
from app.schemas.request_schema import serialize_exchange_request
from app.services.user_service import get_dashboard_summary

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("")
@jwt_required()
def get_dashboard():
    """Return aggregated dashboard data for the authenticated user."""
    user = get_current_user()
    summary = get_dashboard_summary(user)

    recommended = []
    for peer, score in summary["recommended_users"]:
        peer_data = serialize_public_profile(peer)
        peer_data["match_score"] = score
        recommended.append(peer_data)

    return (
        jsonify(
            {
                "user": serialize_profile(user),
                "stats": summary["stats"],
                "recent_activity": [
                    serialize_notification(item) for item in summary["recent_activity"]
                ],
                "recommended_users": recommended,
                "incoming_requests": [
                    serialize_exchange_request(req) for req in summary["incoming_requests"]
                ],
            }
        ),
        200,
    )
