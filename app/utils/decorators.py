"""Route decorators and redirect safety helpers for farmer authentication."""

from functools import wraps
from urllib.parse import urlparse

from flask import flash, g, redirect, request, url_for


def is_safe_redirect_url(target: str | None) -> bool:
    """Allow only relative same-host redirect paths to prevent open-redirect attacks."""
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


def login_required(view_func):
    """Redirect unauthenticated visitors to the login page, preserving safe next target."""

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if getattr(g, "user", None) is None:
            flash("Please sign in to access your farmer workspace.", "info")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view_func(*args, **kwargs)

    return wrapped_view
