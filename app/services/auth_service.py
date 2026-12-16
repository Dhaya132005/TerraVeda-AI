"""Authentication and farmer profile business logic service."""

from werkzeug.security import check_password_hash, generate_password_hash

from app.repositories.base_repository import BaseRepository
from app.utils.validators import (
    validate_login,
    validate_password_change,
    validate_profile_update,
    validate_registration,
)


def sanitize_farmer(farmer: dict | None) -> dict | None:
    """Return a copy of the farmer record without sensitive password_hash."""
    if not farmer:
        return None
    return {k: v for k, v in farmer.items() if k != "password_hash"}


class AuthService:
    """Coordinates farmer registration, credential verification, and profile updates."""

    def __init__(self, repository: BaseRepository) -> None:
        self.repository = repository

    def register_farmer(
        self,
        name: str,
        email: str,
        password: str,
        confirm_password: str,
        phone: str = "",
    ) -> tuple[dict | None, dict[str, str]]:
        """Validate inputs, hash password, and persist a new farmer account."""
        errors = validate_registration(name, email, password, confirm_password, phone)
        if errors:
            return None, errors

        if self.repository.get_farmer_by_email(email) is not None:
            return None, {"email": "An account with this email address already exists."}

        password_hash = generate_password_hash(password)
        created = self.repository.create_farmer(
            {
                "name": name,
                "email": email,
                "phone": phone,
                "password_hash": password_hash,
            }
        )
        return sanitize_farmer(created), {}

    def authenticate_farmer(self, email: str, password: str) -> tuple[dict | None, dict[str, str]]:
        """Verify email and password against stored hash without leaking account existence."""
        errors = validate_login(email, password)
        if errors:
            return None, errors

        farmer = self.repository.get_farmer_by_email(email)
        if not farmer or not check_password_hash(farmer["password_hash"], password):
            return None, {"form": "Invalid email or password. Please check your credentials."}

        return sanitize_farmer(farmer), {}

    def get_farmer_profile(self, farmer_id: str) -> dict | None:
        """Fetch sanitized profile details for an authenticated farmer."""
        farmer = self.repository.get_farmer_by_id(farmer_id)
        return sanitize_farmer(farmer)

    def update_profile(
        self,
        farmer_id: str,
        name: str,
        phone: str = "",
        farm_location: str = "",
    ) -> tuple[dict | None, dict[str, str]]:
        """Validate and persist farmer profile updates."""
        errors = validate_profile_update(name, phone, farm_location)
        if errors:
            return None, errors

        updated = self.repository.update_farmer(
            farmer_id,
            {
                "name": name,
                "phone": phone,
                "farm_location": farm_location,
            },
        )
        if not updated:
            return None, {"form": "Farmer account could not be located."}
        return sanitize_farmer(updated), {}

    def change_password(
        self,
        farmer_id: str,
        current_password: str,
        new_password: str,
        confirm_password: str,
    ) -> tuple[bool, dict[str, str]]:
        """Verify current password before updating to a new hashed password."""
        errors = validate_password_change(current_password, new_password, confirm_password)
        if errors:
            return False, errors

        farmer = self.repository.get_farmer_by_id(farmer_id)
        if not farmer:
            return False, {"form": "Farmer account could not be located."}

        if not check_password_hash(farmer["password_hash"], current_password):
            return False, {"current_password": "Current password is incorrect."}

        new_hash = generate_password_hash(new_password)
        self.repository.update_farmer(farmer_id, {"password_hash": new_hash})
        return True, {}
