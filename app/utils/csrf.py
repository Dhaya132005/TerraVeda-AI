"""Lightweight session-backed CSRF token protection without external dependencies."""

import hmac
import secrets
from flask import abort, current_app, request, session


def get_csrf_token() -> str:
    """Return the active session CSRF token, creating one if absent."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf_token() -> None:
    """Verify submitted CSRF token on state-changing requests."""
    if not current_app.config.get("CSRF_ENABLED", True):
        return
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return

    session_token = session.get("_csrf_token")
    submitted_token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not session_token or not submitted_token or not hmac.compare_digest(session_token, submitted_token):
        abort(403)
