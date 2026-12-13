"""Shared domain exceptions for the service layer."""


class ConflictError(Exception):
    """Raised when an operation violates a uniqueness constraint."""


class AuthenticationError(Exception):
    """Raised when user credentials are invalid."""


class NotFoundError(Exception):
    """Raised when a requested resource does not exist."""


class ForbiddenError(Exception):
    """Raised when an authenticated user attempts an unauthorized action."""


class ValidationError(Exception):
    """Raised when domain validation fails."""
