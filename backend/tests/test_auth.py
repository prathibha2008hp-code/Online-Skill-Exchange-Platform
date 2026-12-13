"""Tests for authentication endpoints, token lifecycle, and security rules."""

from datetime import timedelta

import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.models import TokenBlocklist, User


def test_register_success_normalizes_email_and_hides_password(client, db_session):
    """POST /api/auth/register creates a hashed user and omits password fields."""
    response = client.post(
        "/api/auth/register",
        json={
            "name": "  Maya Patel ",
            "email": "  Maya@SkillSwap.Demo ",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["message"] == "User registered successfully."
    user_payload = data["user"]
    assert user_payload["name"] == "Maya Patel"
    assert user_payload["email"] == "maya@skillswap.demo"
    assert user_payload["bio"] == ""
    assert "password" not in user_payload
    assert "password_hash" not in user_payload

    stored = db_session.query(User).filter_by(email="maya@skillswap.demo").one()
    assert stored.password_hash != "StrongPassword123"
    assert stored.check_password("StrongPassword123") is True


def test_register_validation_rejects_invalid_inputs(client, db_session):
    """POST /api/auth/register rejects missing, malformed, or weak fields."""
    bad_body = client.post("/api/auth/register", data="not-json", content_type="text/plain")
    assert bad_body.status_code == 400

    invalid = client.post(
        "/api/auth/register",
        json={"name": "A", "email": "bad-email", "password": "short"},
    )
    assert invalid.status_code == 400
    fields = invalid.get_json()["fields"]
    assert set(fields.keys()) == {"name", "email", "password"}

    whitespace_pw = client.post(
        "/api/auth/register",
        json={"name": "Maya Patel", "email": "maya@skillswap.demo", "password": "        "},
    )
    assert whitespace_pw.status_code == 400
    assert "password" in whitespace_pw.get_json()["fields"]


def test_register_rejects_duplicate_email_case_insensitively(client, db_session):
    """POST /api/auth/register rejects duplicate normalized email with 409."""
    first = client.post(
        "/api/auth/register",
        json={"name": "Maya Patel", "email": "maya@skillswap.demo", "password": "Password123"},
    )
    assert first.status_code == 201

    duplicate = client.post(
        "/api/auth/register",
        json={"name": "Maya Two", "email": "MAYA@skillswap.demo", "password": "Password456"},
    )
    assert duplicate.status_code == 409
    assert "already exists" in duplicate.get_json()["error"].lower()


def test_login_success_and_generic_invalid_credentials(client, db_session):
    """POST /api/auth/login returns JWT on valid credentials and generic 401 otherwise."""
    client.post(
        "/api/auth/register",
        json={"name": "Leo Kim", "email": "leo@skillswap.demo", "password": "LeoPassword123"},
    )

    ok_res = client.post(
        "/api/auth/login",
        json={"email": "  LEO@skillswap.demo ", "password": "LeoPassword123"},
    )
    assert ok_res.status_code == 200
    ok_data = ok_res.get_json()
    assert isinstance(ok_data["access_token"], str) and len(ok_data["access_token"]) > 20
    assert ok_data["token_type"] == "Bearer"
    assert ok_data["expires_in"] > 0
    assert ok_data["user"]["email"] == "leo@skillswap.demo"
    assert "password_hash" not in ok_data["user"]

    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": "leo@skillswap.demo", "password": "WrongPassword"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "nobody@skillswap.demo", "password": "LeoPassword123"},
    )
    assert wrong_pw.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_pw.get_json() == unknown_email.get_json() == {
        "error": "Invalid email or password."
    }


def test_me_requires_valid_token_and_returns_safe_user(client, db_session):
    """GET /api/auth/me blocks unauthenticated/invalid requests and returns current user."""
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code
        == 401
    )

    client.post(
        "/api/auth/register",
        json={"name": "Sophia Chen", "email": "sophia@skillswap.demo", "password": "Password123"},
    )
    token = client.post(
        "/api/auth/login",
        json={"email": "sophia@skillswap.demo", "password": "Password123"},
    ).get_json()["access_token"]

    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    user_data = me_res.get_json()["user"]
    assert user_data["name"] == "Sophia Chen"
    assert user_data["email"] == "sophia@skillswap.demo"
    assert "password_hash" not in user_data


def test_expired_token_is_rejected(app, client, db_session):
    """Expired JWT tokens must be rejected with 401."""
    client.post(
        "/api/auth/register",
        json={"name": "Noah Williams", "email": "noah@skillswap.demo", "password": "Password123"},
    )
    user = db_session.query(User).filter_by(email="noah@skillswap.demo").one()

    with app.app_context():
        expired_token = create_access_token(
            identity=str(user.id),
            expires_delta=timedelta(seconds=-5),
        )

    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert res.status_code == 401
    assert res.get_json()["error"] == "Authentication token has expired."


def test_logout_revokes_token_and_blocks_reuse(client, db_session):
    """POST /api/auth/logout blocks the active token in DB while allowing fresh logins."""
    assert client.post("/api/auth/logout").status_code == 401

    client.post(
        "/api/auth/register",
        json={"name": "Priya Nair", "email": "priya@skillswap.demo", "password": "Password123"},
    )
    token = client.post(
        "/api/auth/login",
        json={"email": "priya@skillswap.demo", "password": "Password123"},
    ).get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/auth/me", headers=headers).status_code == 200

    logout_res = client.post("/api/auth/logout", headers=headers)
    assert logout_res.status_code == 200
    assert logout_res.get_json() == {"message": "Successfully logged out."}
    assert db_session.query(TokenBlocklist).count() == 1

    # Revoked token cannot access protected routes or log out again
    reused_me = client.get("/api/auth/me", headers=headers)
    assert reused_me.status_code == 401
    assert reused_me.get_json()["error"] == "Authentication token has been revoked."
    assert client.post("/api/auth/logout", headers=headers).status_code == 401

    # Fresh login issues a new token that works normally
    new_token = client.post(
        "/api/auth/login",
        json={"email": "priya@skillswap.demo", "password": "Password123"},
    ).get_json()["access_token"]
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_token}"}).status_code
        == 200
    )


def test_missing_secret_keys_fail_fast(monkeypatch):
    """Non-testing configurations must refuse to boot without explicit secrets."""
    from app.config import ProductionConfig

    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", None)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
