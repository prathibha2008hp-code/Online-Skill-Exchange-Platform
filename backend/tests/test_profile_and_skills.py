"""Tests for user profile and skills API endpoints."""


def _register_and_login(client, name: str, email: str, password: str = "Password123") -> dict[str, str]:
    """Helper to register a user and return Authorization headers."""
    reg = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert reg.status_code == 201
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    token = login.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_profile_requires_authentication(client, db_session):
    """Profile and personal skill endpoints must reject unauthenticated requests."""
    assert client.get("/api/users/me").status_code == 401
    assert client.put("/api/users/me", json={"name": "Hack"}).status_code == 401
    assert client.get("/api/users/me/skills").status_code == 401
    assert client.post("/api/users/me/skills/offered", json={"name": "Python"}).status_code == 401
    assert client.post("/api/users/me/skills/wanted", json={"name": "Java"}).status_code == 401
    assert client.delete("/api/users/me/skills/offered/1").status_code == 401
    assert client.delete("/api/users/me/skills/wanted/1").status_code == 401
    assert client.post("/api/skills", json={"name": "Python"}).status_code == 401


def test_profile_retrieval_and_update(client, db_session):
    """GET and PUT /api/users/me retrieve and update allowed profile fields safely."""
    headers = _register_and_login(client, "Maya Patel", "maya@skillswap.demo")

    get_res = client.get("/api/users/me", headers=headers)
    assert get_res.status_code == 200
    initial = get_res.get_json()["user"]
    assert initial["name"] == "Maya Patel"
    assert initial["availability"] == "Flexible"
    assert initial["avatar_color"] == "lavender"
    assert "password_hash" not in initial

    update_res = client.put(
        "/api/users/me",
        headers=headers,
        json={
            "name": "Maya R. Patel",
            "bio": "Curious CS student learning design.",
            "college": "UC Berkeley",
            "major": "Computer Science",
            "location": "Berkeley, CA",
            "availability": "Weekday evenings",
            "avatar_color": "mint",
            "photo_url": "https://example.com/maya.jpg",
        },
    )
    assert update_res.status_code == 200
    updated = update_res.get_json()["user"]
    assert updated["name"] == "Maya R. Patel"
    assert updated["bio"] == "Curious CS student learning design."
    assert updated["college"] == "UC Berkeley"
    assert updated["major"] == "Computer Science"
    assert updated["location"] == "Berkeley, CA"
    assert updated["availability"] == "Weekday evenings"
    assert updated["avatar_color"] == "mint"
    assert updated["photo_url"] == "https://example.com/maya.jpg"
    assert "password_hash" not in updated


def test_profile_update_validation_and_protected_fields(client, db_session):
    """PUT /api/users/me rejects invalid inputs and attempts to alter protected fields."""
    headers = _register_and_login(client, "Leo Kim", "leo@skillswap.demo")

    tamper = client.put(
        "/api/users/me",
        headers=headers,
        json={"user_id": 999, "email": "other@skillswap.demo", "password_hash": "x"},
    )
    assert tamper.status_code == 400
    fields = tamper.get_json()["fields"]
    assert {"user_id", "email", "password_hash"}.issubset(fields.keys())

    invalid = client.put(
        "/api/users/me",
        headers=headers,
        json={
            "name": "L",
            "availability": "Midnight",
            "avatar_color": "neon",
            "photo_url": "javascript:alert(1)",
        },
    )
    assert invalid.status_code == 400
    bad_fields = invalid.get_json()["fields"]
    assert set(bad_fields.keys()) == {"name", "availability", "avatar_color", "photo_url"}


def test_skill_creation_duplicate_prevention_and_search(client, db_session):
    """POST /api/skills prevents duplicates; GET /api/skills supports category & search."""
    headers = _register_and_login(client, "Sophia Chen", "sophia@skillswap.demo")

    s1 = client.post("/api/skills", headers=headers, json={"name": "Python", "category": "Technology"})
    s2 = client.post("/api/skills", headers=headers, json={"name": "Figma", "category": "Design"})
    s3 = client.post("/api/skills", headers=headers, json={"name": "PyTorch", "category": "Technology"})
    assert s1.status_code == 201
    assert s2.status_code == 201
    assert s3.status_code == 201

    # Case-insensitive duplicate rejected
    dup = client.post("/api/skills", headers=headers, json={"name": "python", "category": "Technology"})
    assert dup.status_code == 409

    # Invalid category rejected
    bad_cat = client.post("/api/skills", headers=headers, json={"name": "Cooking", "category": "Food"})
    assert bad_cat.status_code == 400

    # List all
    all_res = client.get("/api/skills")
    assert all_res.status_code == 200
    assert [s["name"] for s in all_res.get_json()["skills"]] == ["Figma", "PyTorch", "Python"]

    # Filter by category
    design_res = client.get("/api/skills?category=Design")
    assert design_res.status_code == 200
    assert [s["name"] for s in design_res.get_json()["skills"]] == ["Figma"]

    # Filter by search + category
    tech_py_res = client.get("/api/skills?category=Technology&search=py")
    assert tech_py_res.status_code == 200
    assert [s["name"] for s in tech_py_res.get_json()["skills"]] == ["PyTorch", "Python"]


def test_user_offered_and_wanted_skills_and_duplicate_prevention(client, db_session):
    """Users can add offered/wanted skills, fetch them, and duplicates are rejected."""
    headers = _register_and_login(client, "Priya Nair", "priya@skillswap.demo")

    python_skill = client.post(
        "/api/skills", headers=headers, json={"name": "Python", "category": "Technology"}
    ).get_json()["skill"]

    # Add offered by skill_id
    off_res = client.post(
        "/api/users/me/skills/offered",
        headers=headers,
        json={"skill_id": python_skill["id"], "proficiency_level": "Advanced"},
    )
    assert off_res.status_code == 201
    assert off_res.get_json()["offered_skill"]["name"] == "Python"
    assert off_res.get_json()["offered_skill"]["proficiency_level"] == "Advanced"

    # Duplicate offered skill rejected
    dup_off = client.post(
        "/api/users/me/skills/offered",
        headers=headers,
        json={"skill_id": python_skill["id"], "proficiency_level": "Beginner"},
    )
    assert dup_off.status_code == 409

    # Missing skill_id returns 404
    missing_off = client.post(
        "/api/users/me/skills/offered",
        headers=headers,
        json={"skill_id": 9999},
    )
    assert missing_off.status_code == 404

    # Add wanted by name (auto-creates catalog skill if new)
    want_res = client.post(
        "/api/users/me/skills/wanted",
        headers=headers,
        json={"name": "Figma", "category": "Design"},
    )
    assert want_res.status_code == 201
    assert want_res.get_json()["wanted_skill"]["name"] == "Figma"

    # Duplicate wanted skill rejected
    dup_want = client.post(
        "/api/users/me/skills/wanted",
        headers=headers,
        json={"name": "figma"},
    )
    assert dup_want.status_code == 409

    # Retrieve user's skills
    me_skills = client.get("/api/users/me/skills", headers=headers)
    assert me_skills.status_code == 200
    payload = me_skills.get_json()
    assert len(payload["offered"]) == 1
    assert len(payload["wanted"]) == 1
    assert payload["offered"][0]["name"] == "Python"
    assert payload["wanted"][0]["name"] == "Figma"


def test_delete_own_skills_and_prevent_deleting_other_users_skills(client, db_session):
    """Users can delete their own skill entries but cannot delete another user's skills."""
    maya_headers = _register_and_login(client, "Maya Patel", "maya@skillswap.demo")
    leo_headers = _register_and_login(client, "Leo Kim", "leo@skillswap.demo")

    maya_off_id = client.post(
        "/api/users/me/skills/offered",
        headers=maya_headers,
        json={"name": "Python", "category": "Technology", "proficiency_level": "Advanced"},
    ).get_json()["offered_skill"]["id"]
    maya_want_id = client.post(
        "/api/users/me/skills/wanted",
        headers=maya_headers,
        json={"name": "Java", "category": "Technology"},
    ).get_json()["wanted_skill"]["id"]

    # Leo tries to delete Maya's offered and wanted skills -> 403 Forbidden
    forbidden_off = client.delete(f"/api/users/me/skills/offered/{maya_off_id}", headers=leo_headers)
    forbidden_want = client.delete(f"/api/users/me/skills/wanted/{maya_want_id}", headers=leo_headers)
    assert forbidden_off.status_code == 403
    assert forbidden_want.status_code == 403

    # Maya's skills are still intact
    maya_skills = client.get("/api/users/me/skills", headers=maya_headers).get_json()
    assert len(maya_skills["offered"]) == 1
    assert len(maya_skills["wanted"]) == 1

    # Maya deletes her own skills -> 200 OK
    assert (
        client.delete(f"/api/users/me/skills/offered/{maya_off_id}", headers=maya_headers).status_code
        == 200
    )
    assert (
        client.delete(f"/api/users/me/skills/wanted/{maya_want_id}", headers=maya_headers).status_code
        == 200
    )

    # Deleting again returns 404
    assert (
        client.delete(f"/api/users/me/skills/offered/{maya_off_id}", headers=maya_headers).status_code
        == 404
    )
    assert (
        client.delete(f"/api/users/me/skills/wanted/{maya_want_id}", headers=maya_headers).status_code
        == 404
    )

    after = client.get("/api/users/me/skills", headers=maya_headers).get_json()
    assert after == {"offered": [], "wanted": []}
