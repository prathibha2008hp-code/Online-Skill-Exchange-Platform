"""Tests for peer discovery, public profiles, dashboard aggregation, and CORS."""


def _setup_user(
    client,
    name: str,
    email: str,
    *,
    college: str = "UC Berkeley",
    major: str = "CS",
    bio: str = "",
    offered: list[tuple[str, str, str]] | None = None,
    wanted: list[str] | None = None,
):
    """Register, log in, update bio/skills, and return (user_dict, headers)."""
    reg = client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": "Password123",
            "college": college,
            "major": major,
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "Password123"},
    ).get_json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    if bio:
        assert client.put("/api/users/me", headers=headers, json={"bio": bio}).status_code == 200
    for skill_name, category, level in offered or []:
        res = client.post(
            "/api/users/me/skills/offered",
            headers=headers,
            json={"name": skill_name, "category": category, "proficiency_level": level},
        )
        assert res.status_code == 201
    for skill_name in wanted or []:
        res = client.post(
            "/api/users/me/skills/wanted",
            headers=headers,
            json={"name": skill_name},
        )
        assert res.status_code == 201
    return client.get("/api/users/me", headers=headers).get_json()["user"], headers


def test_discovery_endpoints_and_safe_serialization(client, db_session):
    """GET /api/users and GET /api/users/<id> filter safely without leaking private fields."""
    maya, maya_headers = _setup_user(
        client,
        "Maya Patel",
        "maya@skillswap.demo",
        offered=[("Python", "Technology", "Advanced")],
        wanted=["Figma"],
    )
    leo, _ = _setup_user(
        client,
        "Leo Kim",
        "leo@skillswap.demo",
        college="Stanford University",
        offered=[("Java", "Technology", "Advanced")],
        wanted=["Python"],
    )
    sophia, _ = _setup_user(
        client,
        "Sophia Chen",
        "sophia@skillswap.demo",
        college="California College of the Arts",
        offered=[("Figma", "Design", "Advanced")],
        wanted=["Python"],
    )

    # Guest sees all 3 users, without email or password_hash
    guest_res = client.get("/api/users")
    assert guest_res.status_code == 200
    guest_users = guest_res.get_json()["users"]
    assert len(guest_users) == 3
    for u in guest_users:
        assert "email" not in u
        assert "password_hash" not in u

    # Authenticated user excludes self
    maya_discover = client.get("/api/users", headers=maya_headers)
    assert maya_discover.status_code == 200
    assert {u["id"] for u in maya_discover.get_json()["users"]} == {leo["id"], sophia["id"]}

    # Category filter
    design_res = client.get("/api/users?category=Design", headers=maya_headers)
    assert [u["name"] for u in design_res.get_json()["users"]] == ["Sophia Chen"]

    # Search filter across college/skill
    stanford_res = client.get("/api/users?search=stanford", headers=maya_headers)
    assert [u["name"] for u in stanford_res.get_json()["users"]] == ["Leo Kim"]

    # Public profile detail
    detail = client.get(f"/api/users/{sophia['id']}")
    assert detail.status_code == 200
    assert detail.get_json()["user"]["offered_skills"][0]["name"] == "Figma"
    assert "email" not in detail.get_json()["user"]
    assert client.get("/api/users/99999").status_code == 404


def test_dashboard_endpoint_requires_auth_and_aggregates_data(client, db_session):
    """GET /api/dashboard returns stats, match scores, recent activity, and pending requests."""
    assert client.get("/api/dashboard").status_code == 401

    maya, maya_headers = _setup_user(
        client,
        "Maya Patel",
        "maya@skillswap.demo",
        bio="CS student",
        offered=[("Python", "Technology", "Advanced")],
        wanted=["Figma"],
    )
    sophia, sophia_headers = _setup_user(
        client,
        "Sophia Chen",
        "sophia@skillswap.demo",
        offered=[("Figma", "Design", "Advanced")],
        wanted=["Python"],
    )
    figma_id = sophia["offered_skills"][0]["skill_id"]
    python_id = maya["offered_skills"][0]["skill_id"]

    # Sophia sends a request to Maya
    req_res = client.post(
        "/api/requests",
        headers=sophia_headers,
        json={
            "receiver_id": maya["id"],
            "offered_skill_id": figma_id,
            "requested_skill_id": python_id,
        },
    )
    assert req_res.status_code == 201

    dash_res = client.get("/api/dashboard", headers=maya_headers)
    assert dash_res.status_code == 200
    data = dash_res.get_json()
    assert data["stats"]["offered_count"] == 1
    assert data["stats"]["wanted_count"] == 1
    assert data["stats"]["incoming_pending_count"] == 1
    assert data["stats"]["unread_notifications_count"] == 1
    # base 25 + bio 25 + offered 25 + wanted 15 = 90
    assert data["stats"]["profile_score"] == 90
    assert data["recommended_users"][0]["name"] == "Sophia Chen"
    # mutual overlap (Python + Figma = 2) -> 72 + 24 = 96
    assert data["recommended_users"][0]["match_score"] == 96
    assert len(data["incoming_requests"]) == 1
    assert len(data["recent_activity"]) == 1


def test_cors_headers_for_configured_frontend_origin(client):
    """CORS allows configured frontend origins on /api/* endpoints."""
    res = client.get("/api/health", headers={"Origin": "http://localhost:8000"})
    assert res.status_code == 200
    assert res.headers.get("Access-Control-Allow-Origin") == "http://localhost:8000"
