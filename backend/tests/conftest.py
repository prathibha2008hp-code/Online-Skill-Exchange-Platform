"""Shared pytest fixtures for the SkillSwap backend test suite."""

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    """Create a Flask app configured for testing."""
    application = create_app("testing")
    yield application


@pytest.fixture()
def client(app):
    """Provide a Flask test client for making HTTP requests."""
    return app.test_client()


@pytest.fixture()
def db_session(app):
    """Create all database tables for a test and clean up afterward."""
    with app.app_context():
        db.create_all()
        yield db.session
        db.session.remove()
        db.drop_all()
