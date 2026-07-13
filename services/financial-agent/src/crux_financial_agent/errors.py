"""Domain failures that are safe to map to bounded API problems."""

from __future__ import annotations


class GuardrailViolation(RuntimeError):
    """An expected fail-closed policy decision."""

    def __init__(self, code: str, message: str, *, status_code: int = 422) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class AuthenticationFailed(GuardrailViolation):
    """Internal caller authentication failed."""

    def __init__(self) -> None:
        super().__init__(
            "UNAUTHENTICATED",
            "Internal service authentication is required.",
            status_code=401,
        )


class ModelInvariantError(RuntimeError):
    """A model result failed integrity checks and must not be published."""
