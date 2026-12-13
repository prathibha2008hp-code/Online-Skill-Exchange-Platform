"""Tests for exchange request API endpoints, ownership, and state transitions."""

from app.models import Notification


def _setup_user(client, name: str, email: str, offered_skill_name: str | None = None, category: str = "Technology"):
    """Register, log in, and optionally add an offered skill; return (user_dict, headers, skill_id)."""
    client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "Password123"},
    )
    login_data = client.post(
        "/api/auth/login",
        json={"email": email, "password": "Password123"},
    ).get_json()
    headers = {"Authorization": f"Bearer {login_data['access_token']}"}
    skill_id = None
    if offered_skill_name:
        res = client.post(
            "/api/users/me/skills/offered",
            headers=headers,
            json={
                "name": offered_skill_name,
                "category": category,
                "proficiency_level": "Advanced",
            },
        )
        assert res.status_code == 201
        skill_id = res.get_json()["offered_skill"]["skill_id"]
    return login_data["user"], headers, skill_id


def test_requests_require_authentication(client, db_session):
    """All exchange request endpoints must reject unauthenticated calls."""
    assert client.post("/api/requests", json={}).status_code == 401
    assert client.get("/api/requests").status_code == 401
    assert client.get("/api/requests/1").status_code == 401
    assert client.patch("/api/requests/1", json={"status": "accepted"}).status_code == 401


def test_create_valid_exchange_request_and_safe_payload(client, db_session):
    """POST /api/requests creates a pending request with safe user/skill details."""
    maya, maya_headers, python_id = _setup_user(client, "Maya Patel", "maya@skillswap.demo", "Python")
    leo, _, java_id = _setup_user(client, "Leo Kim", "leo@skillswap.demo", "Java")

    res = client.post(
        "/api/requests",
        headers=maya_headers,
        json={
            "receiver_id": leo["id"],
            "offered_skill_id": python_id,
            "requested_skill_id": java_id,
            "message": "Happy to trade Python tips for Java!",
        },
    )
    assert res.status_code == 201
    req = res.get_json()["request"]
    assert req["status"] == "pending"
    assert req["sender_id"] == maya["id"]
    assert req["receiver_id"] == leo["id"]
    assert req["message"] == "Happy to trade Python tips for Java!"
    assert req["offered_skill"]["name"] == "Python"
    assert req["requested_skill"]["name"] == "Java"
    assert req["sender"]["name"] == "Maya Patel"
    assert req["receiver"]["name"] == "Leo Kim"
    # Ensure sensitive data is excluded
    for person in (req["sender"], req["receiver"]):
        assert "password_hash" not in person
        assert "email" not in person

    # Duplicate pending request is rejected
    dup = client.post(
        "/api/requests",
        headers=maya_headers,
        json={
            "receiver_id": leo["id"],
            "offered_skill_id": python_id,
            "requested_skill_id": java_id,
        },
    )
    assert dup.status_code == 409
    # Only the first valid request should have created a receiver notification
    assert db_session.query(Notification).count() == 1


def test_create_request_prevents_self_request_and_invalid_skill_ownership(client, db_session):
    """Requests must fail on self-request, missing records, or unowned skills."""
    maya, maya_headers, python_id = _setup_user(client, "Maya Patel", "maya@skillswap.demo", "Python")
    leo, _, java_id = _setup_user(client, "Leo Kim", "leo@skillswap.demo", "Java")
    figma_id = client.post(
        "/api/skills",
        headers=maya_headers,
        json={"name": "Figma", "category": "Design"},
    ).get_json()["skill"]["id"]

    # Self-request
    self_res = client.post(
        "/api/requests",
        headers=maya_headers,
        json={
            "receiver_id": maya["id"],
            "offered_skill_id": python_id,
            "requested_skill_id": python_id,
        },
    )
    assert self_res.status_code == 400

    # Sender does not own offered skill (Figma)
    bad_sender_skill = client.post(
        "/api/requests",
        headers=maya_headers,
        json={
            "receiver_id": leo["id"],
            "offered_skill_id": figma_id,
            "requested_skill_id": java_id,
        },
    )
    assert bad_sender_skill.status_code == 400

    # Receiver does not own requested skill (Figma)
    bad_receiver_skill = client.post(
        "/api/requests",
        headers=maya_headers,
        json={
            "receiver_id": leo["id"],
            "offered_skill_id": python_id,
            "requested_skill_id": figma_id,
        },
    )
    assert bad_receiver_skill.status_code == 400

    # Non-existent receiver
    missing_user = client.post(
        "/api/requests",
        headers=maya_headers,
        json={
            "receiver_id": 99999,
            "offered_skill_id": python_id,
            "requested_skill_id": java_id,
        },
    )
    assert missing_user.status_code == 404


def test_list_requests_incoming_outgoing_and_status_filter(client, db_session):
    """GET /api/requests separates incoming/outgoing and supports ?status= filtering."""
    _, maya_headers, python_id = _setup_user(client, "Maya Patel", "maya@skillswap.demo", "Python")
    leo, leo_headers, java_id = _setup_user(client, "Leo Kim", "leo@skillswap.demo", "Java")
    sophia, sophia_headers, figma_id = _setup_user(
        client, "Sophia Chen", "sophia@skillswap.demo", "Figma", category="Design"
    )

    # Maya -> Leo (accepted), Maya -> Sophia (pending)
    r1 = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    ).get_json()["request"]
    client.patch(f"/api/requests/{r1['id']}", headers=leo_headers, json={"status": "accepted"})

    r2 = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": sophia["id"], "offered_skill_id": python_id, "requested_skill_id": figma_id},
    ).get_json()["request"]

    # Leo -> Maya (pending)
    r3 = client.post(
        "/api/requests",
        headers=leo_headers,
        json={"receiver_id": r1["sender_id"], "offered_skill_id": java_id, "requested_skill_id": python_id},
    ).get_json()["request"]

    maya_all = client.get("/api/requests", headers=maya_headers)
    assert maya_all.status_code == 200
    assert [r["id"] for r in maya_all.get_json()["incoming"]] == [r3["id"]]
    assert {r["id"] for r in maya_all.get_json()["outgoing"]} == {r1["id"], r2["id"]}

    maya_pending = client.get("/api/requests?status=pending", headers=maya_headers)
    assert maya_pending.status_code == 200
    assert [r["id"] for r in maya_pending.get_json()["incoming"]] == [r3["id"]]
    assert [r["id"] for r in maya_pending.get_json()["outgoing"]] == [r2["id"]]

    maya_accepted = client.get("/api/requests?status=accepted", headers=maya_headers)
    assert maya_accepted.status_code == 200
    assert maya_accepted.get_json()["incoming"] == []
    assert [r["id"] for r in maya_accepted.get_json()["outgoing"]] == [r1["id"]]

    # Sophia does not see Maya<->Leo requests
    sophia_all = client.get("/api/requests", headers=sophia_headers).get_json()
    assert [r["id"] for r in sophia_all["incoming"]] == [r2["id"]]
    assert sophia_all["outgoing"] == []

    # Invalid status filter returns 400
    assert client.get("/api/requests?status=invalid", headers=maya_headers).status_code == 400


def test_accept_reject_cancel_and_unauthorized_transitions(client, db_session):
    """Verify participant permissions, detail access, and finalization rules."""
    _, maya_headers, python_id = _setup_user(client, "Maya Patel", "maya@skillswap.demo", "Python")
    leo, leo_headers, java_id = _setup_user(client, "Leo Kim", "leo@skillswap.demo", "Java")
    _, sophia_headers, _ = _setup_user(client, "Sophia Chen", "sophia@skillswap.demo", "Figma", "Design")

    # Request 1: Maya -> Leo
    req1_id = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    ).get_json()["request"]["id"]

    # Detail access: sender and receiver allowed, third party forbidden
    assert client.get(f"/api/requests/{req1_id}", headers=maya_headers).status_code == 200
    assert client.get(f"/api/requests/{req1_id}", headers=leo_headers).status_code == 200
    assert client.get(f"/api/requests/{req1_id}", headers=sophia_headers).status_code == 403
    assert client.get("/api/requests/99999", headers=maya_headers).status_code == 404

    # Sender cannot accept/reject; receiver cannot cancel; third party cannot patch
    assert client.patch(f"/api/requests/{req1_id}", headers=maya_headers, json={"status": "accepted"}).status_code == 403
    assert client.patch(f"/api/requests/{req1_id}", headers=maya_headers, json={"status": "rejected"}).status_code == 403
    assert client.patch(f"/api/requests/{req1_id}", headers=leo_headers, json={"status": "cancelled"}).status_code == 403
    assert client.patch(f"/api/requests/{req1_id}", headers=sophia_headers, json={"status": "accepted"}).status_code == 403

    # Invalid status value -> 400
    assert client.patch(f"/api/requests/{req1_id}", headers=leo_headers, json={"status": "pending"}).status_code == 400

    # Receiver accepts -> 200
    accept_res = client.patch(f"/api/requests/{req1_id}", headers=leo_headers, json={"status": "accepted"})
    assert accept_res.status_code == 200
    assert accept_res.get_json()["request"]["status"] == "accepted"

    # Finalized request cannot be modified again -> 409
    assert client.patch(f"/api/requests/{req1_id}", headers=leo_headers, json={"status": "rejected"}).status_code == 409
    assert client.patch(f"/api/requests/{req1_id}", headers=maya_headers, json={"status": "cancelled"}).status_code == 409

    # Request 2: Maya -> Leo, receiver rejects
    req2_id = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    ).get_json()["request"]["id"]
    reject_res = client.patch(f"/api/requests/{req2_id}", headers=leo_headers, json={"status": "rejected"})
    assert reject_res.status_code == 200
    assert reject_res.get_json()["request"]["status"] == "rejected"
    assert client.patch(f"/api/requests/{req2_id}", headers=maya_headers, json={"status": "cancelled"}).status_code == 409

    # Request 3: Maya -> Leo, sender cancels
    req3_id = client.post(
        "/api/requests",
        headers=maya_headers,
        json={"receiver_id": leo["id"], "offered_skill_id": python_id, "requested_skill_id": java_id},
    ).get_json()["request"]["id"]
    cancel_res = client.patch(f"/api/requests/{req3_id}", headers=maya_headers, json={"status": "cancelled"})
    assert cancel_res.status_code == 200
    assert cancel_res.get_json()["request"]["status"] == "cancelled"
    assert client.patch(f"/api/requests/{req3_id}", headers=leo_headers, json={"status": "accepted"}).status_code == 409
