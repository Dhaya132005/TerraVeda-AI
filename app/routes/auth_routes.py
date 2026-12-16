"""Authentication routes: registration, login, logout, and farmer profile management."""

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from app.services.auth_service import AuthService
from app.utils.decorators import is_safe_redirect_url, login_required

auth_bp = Blueprint("auth", __name__)


def _auth_service() -> AuthService:
    """Resolve AuthService wired to the active application repository."""
    return AuthService(current_app.extensions["repository"])


def _start_user_session(farmer_id: str) -> None:
    """Reset session state on login/registration while preserving CSRF continuity."""
    csrf_token = session.get("_csrf_token")
    session.clear()
    if csrf_token:
        session["_csrf_token"] = csrf_token
    session["user_id"] = farmer_id
    session.permanent = True


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle new farmer account registration."""
    if getattr(g, "user", None) is not None:
        return redirect(url_for("crop.dashboard"))

    errors: dict[str, str] = {}
    form_data = {"name": "", "email": "", "phone": ""}

    if request.method == "POST":
        form_data = {
            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "phone": request.form.get("phone", "").strip(),
        }
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        farmer, errors = _auth_service().register_farmer(
            name=form_data["name"],
            email=form_data["email"],
            password=password,
            confirm_password=confirm_password,
            phone=form_data["phone"],
        )
        if farmer:
            _start_user_session(farmer["id"])
            flash(f"Welcome to TerraVeda AI, {farmer['name']}. Your farmer account is active.", "success")
            return redirect(url_for("crop.dashboard"))

    return render_template("auth/register.html", errors=errors, form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing farmer and establish a secure session."""
    if getattr(g, "user", None) is not None:
        return redirect(url_for("crop.dashboard"))

    errors: dict[str, str] = {}
    form_data = {"email": ""}
    next_url = request.args.get("next") or request.form.get("next") or ""

    if request.method == "POST":
        form_data = {"email": request.form.get("email", "").strip()}
        password = request.form.get("password", "")

        farmer, errors = _auth_service().authenticate_farmer(form_data["email"], password)
        if farmer:
            _start_user_session(farmer["id"])
            flash(f"Welcome back, {farmer['name']}.", "success")
            if is_safe_redirect_url(next_url):
                return redirect(next_url)
            return redirect(url_for("crop.dashboard"))

    return render_template("auth/login.html", errors=errors, form_data=form_data, next_url=next_url)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Clear the active farmer session securely."""
    session.clear()
    flash("You have signed out safely.", "info")
    return redirect(url_for("main.landing"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """Display and update the authenticated farmer's profile and password."""
    profile_errors: dict[str, str] = {}
    password_errors: dict[str, str] = {}
    farmer = g.user

    if request.method == "POST":
        action = request.form.get("action", "update_profile")

        if action == "update_profile":
            name = request.form.get("name", "").strip()
            phone = request.form.get("phone", "").strip()
            farm_location = request.form.get("farm_location", "").strip()

            updated, profile_errors = _auth_service().update_profile(
                farmer_id=farmer["id"],
                name=name,
                phone=phone,
                farm_location=farm_location,
            )
            if updated:
                g.user = updated
                farmer = updated
                flash("Your farmer profile details have been updated.", "success")
                return redirect(url_for("auth.profile"))
            # Preserve submitted values on validation failure
            farmer = {
                **farmer,
                "name": name,
                "phone": phone,
                "farm_location": farm_location,
            }

        elif action == "change_password":
            ok, password_errors = _auth_service().change_password(
                farmer_id=farmer["id"],
                current_password=request.form.get("current_password", ""),
                new_password=request.form.get("new_password", ""),
                confirm_password=request.form.get("confirm_password", ""),
            )
            if ok:
                flash("Your password has been updated securely.", "success")
                return redirect(url_for("auth.profile"))

    return render_template(
        "auth/profile.html",
        farmer=farmer,
        profile_errors=profile_errors,
        password_errors=password_errors,
    )
