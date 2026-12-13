"""Tests for the backend health-check endpoint."""


def test_health_endpoint_returns_ok(client):
    """GET /api/health should return HTTP 200 and the expected status payload."""
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "ok",
        "message": "SkillSwap backend is running",
    }
