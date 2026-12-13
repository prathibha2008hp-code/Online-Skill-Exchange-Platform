"""Tests for notifications API endpoints and request-triggered notifications."""


def _setup_user(client, name: str, email: str, offered_skill_name: str, category: str = "Technology"):
    """Register, log in, and add an offered skill; return (user_dict, headers, skill_id)."""
    client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "Password123"},
    )
    login_data = client.post(
        "/api/auth/login",
        json={"email": email, "password": "Password123"},
    ).get_json()
    headers = {"Authorization": f"Bearer {login_data['access_token']}"}
    res = client.post(
        "/api/users/me/skills/offered",
        headers=headers,
        json={"name": offered_skill_name, "category": category, "proficiency_level": "Advanced"},
    )
    assert res.status_code == 201
    return login_data["user"], headers, res.get_json()["offered_skill"]["skill_id"]


def test_notifications_require_authentication(client, db_session):
    """All notification endpoints must reject unauthenticated requests."""
    assert client.get("/api/notifications").status_code == 401
    assert client.patch("/api/notifications/1/read").status_code == 401
    assert client.patch("/api/notifications/read-all").status_code == 401
    assert client.delete("/api/notifications/1").status_code == 401


def test_request_lifecycle_creates_notifications(client, db_session):
    """New, accepted, rejected, and cancelled requests create matching notifications."""
    _, maya_headers, python_id = _setup_user(client, "Maya Patel", "maya@skillswap.demo", "Python")
    leo, leo_headers, java_id = _setup_user(client, "Leo Kim", "leo@skillswap.demo", "Java")

    # 1. Create request -> Leo gets 'request' notification
    r1_id = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    ).get_json()["request"]["id"]

    leo_notes = client.get("/api/notifications", headers=leo_headers).get_json()
    assert leo_notes["unread_count"] == 1
    assert leo_notes["notifications"][0]["kind"] == "request"
    assert leo_notes["notifications"][0]["request_id"] == r1_id
    assert "Maya Patel" in leo_notes["notifications"][0]["message"]

    # 2. Accept request -> Maya gets 'accepted' notification
    assert (
        client.patch(f"/api/requests/{r1_id}", headers=leo_headers, json={"status": "accepted"}).status_code
        == 200
    )

    # 3. Second request rejected -> Maya gets 'update' notification
    r2_id = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    ).get_json()["request"]["id"]
    assert (
        client.patch(f"/api/requests/{r2_id}", headers=leo_headers, json={"status": "rejected"}).status_code
        == 200
    )

    maya_notes = client.get("/api/notifications", headers=maya_headers).get_json()
    assert maya_notes["unread_count"] == 2
    # Ordered newest first: rejected (r2) then accepted (r1)
    assert [n["request_id"] for n in maya_notes["notifications"]] == [r2_id, r1_id]
    assert [n["kind"] for n in maya_notes["notifications"]] == ["update", "accepted"]

    # 4. Third request cancelled -> Leo gets 'update' notification
    r3_id = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    ).get_json()["request"]["id"]
    assert (
        client.patch(f"/api/requests/{r3_id}", headers=maya_headers, json={"status": "cancelled"}).status_code
        == 200
    )

    leo_after = client.get("/api/notifications", headers=leo_headers).get_json()
    assert leo_after["notifications"][0]["kind"] == "update"
    assert leo_after["notifications"][0]["request_id"] == r3_id
    assert "cancelled" in leo_after["notifications"][0]["message"].lower()


def test_unread_filtering_mark_read_mark_all_and_delete(client, db_session):
    """Test unread filter, mark single read, mark all read, delete, and ownership."""
    _, maya_headers, python_id = _setup_user(client, "Maya Patel", "maya@skillswap.demo", "Python")
    leo, leo_headers, java_id = _setup_user(client, "Leo Kim", "leo@skillswap.demo", "Java")
    sophia, sophia_headers, figma_id = _setup_user(
        client, "Sophia Chen", "sophia@skillswap.demo", "Figma", category="Design"
    )

    # Create two notifications for Leo (from Maya and from Sophia)
    client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    )
    client.post(
        "/api/requests",
        headers=sophia_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": figma_id, "requested_skill_id": java_id},
    )
    # Create one notification for Sophia (from Maya)
    client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": sophia["id"], "offered_skill_id": python_id, "requested_skill_id": figma_id},
    )

    leo_all = client.get("/api/notifications", headers=leo_headers).get_json()
    assert len(leo_all["notifications"]) == 2
    assert leo_all["unread_count"] == 2
    first_id = leo_all["notifications"][0]["id"]
    second_id = leo_all["notifications"][1]["id"]

    # Invalid unread filter -> 400
    assert client.get("/api/notifications?unread=maybe", headers=leo_headers).status_code == 400

    # Other user (Maya) cannot read or delete Leo's notification -> 403
    assert client.patch(f"/api/notifications/{first_id}/read", headers=maya_headers).status_code == 403
    assert client.delete(f"/api/notifications/{first_id}", headers=maya_headers).status_code == 403

    # Mark first notification as read
    read_one = client.patch(f"/api/notifications/{first_id}/read", headers=leo_headers)
    assert read_one.status_code == 200
    assert read_one.get_json()["notification"]["is_read"] is True

    # Unread filter returns only second_id
    unread_res = client.get("/api/notifications?unread=true", headers=leo_headers).get_json()
    assert unread_res["unread_count"] == 1
    assert [n["id"] for n in unread_res["notifications"]] == [second_id]

    # Mark all read for Leo; Sophia's unread notification remains unread
    read_all = client.patch("/api/notifications/read-all", headers=leo_headers)
    assert read_all.status_code == 200
    assert read_all.get_json()["updated_count"] == 1

    assert client.get("/api/notifications?unread=true", headers=leo_headers).get_json()["notifications"] == []
    assert client.get("/api/notifications", headers=sophia_headers).get_json()["unread_count"] == 1

    # Delete Leo's notification
    assert client.delete(f"/api/notifications/{first_id}", headers=leo_headers).status_code == 200
    assert client.delete(f"/api/notifications/{first_id}", headers=leo_headers).status_code == 404
    assert client.patch(f"/api/notifications/{first_id}/read", headers=leo_headers).status_code == 404

    remaining = client.get("/api/notifications", headers=leo_headers).get_json()["notifications"]
    assert [n["id"] for n in remaining] == [second_id]
