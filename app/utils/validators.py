"""Input validation helpers for authentication, farmer profile, and crop parameters."""

import math
import re

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[+\d][\d\s\-()]{6,19}$")

CROP_PARAMETER_SPECS = {
    "N": {
        "label": "Nitrogen (N)",
        "unit": "kg/ha",
        "min": 0.0,
        "max": 250.0,
        "step": "1",
        "placeholder": "e.g., 90",
        "group": "soil",
    },
    "P": {
        "label": "Phosphorus (P)",
        "unit": "kg/ha",
        "min": 0.0,
        "max": 250.0,
        "step": "1",
        "placeholder": "e.g., 42",
        "group": "soil",
    },
    "K": {
        "label": "Potassium (K)",
        "unit": "kg/ha",
        "min": 0.0,
        "max": 300.0,
        "step": "1",
        "placeholder": "e.g., 43",
        "group": "soil",
    },
    "ph": {
        "label": "Soil pH",
        "unit": "pH",
        "min": 0.0,
        "max": 14.0,
        "step": "0.1",
        "placeholder": "e.g., 6.5",
        "group": "soil",
    },
    "temperature": {
        "label": "Temperature",
        "unit": "°C",
        "min": -5.0,
        "max": 60.0,
        "step": "0.1",
        "placeholder": "e.g., 24.5",
        "group": "climate",
    },
    "humidity": {
        "label": "Relative Humidity",
        "unit": "%",
        "min": 0.0,
        "max": 100.0,
        "step": "0.1",
        "placeholder": "e.g., 80.0",
        "group": "climate",
    },
    "rainfall": {
        "label": "Rainfall",
        "unit": "mm",
        "min": 0.0,
        "max": 1000.0,
        "step": "0.1",
        "placeholder": "e.g., 200.0",
        "group": "climate",
    },
}


def validate_password_strength(password: str) -> str | None:
    """Ensure password meets minimum length and character diversity requirements."""
    if not password:
        return "Password is required."
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        return "Password must include at least one letter and one number."
    return None


def validate_registration(
    name: str,
    email: str,
    password: str,
    confirm_password: str,
    phone: str = "",
) -> dict[str, str]:
    """Validate farmer registration fields and return a mapping of field errors."""
    errors: dict[str, str] = {}

    clean_name = (name or "").strip()
    clean_email = (email or "").strip()
    clean_phone = (phone or "").strip()

    if len(clean_name) < 2 or len(clean_name) > 80:
        errors["name"] = "Full name must be between 2 and 80 characters."

    if not clean_email or not EMAIL_REGEX.match(clean_email):
        errors["email"] = "Please enter a valid email address."

    pw_error = validate_password_strength(password or "")
    if pw_error:
        errors["password"] = pw_error

    if not confirm_password or password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    if clean_phone and not PHONE_REGEX.match(clean_phone):
        errors["phone"] = "Phone number must contain 7 to 20 valid digits or symbols (+, -, spaces)."

    return errors


def validate_login(email: str, password: str) -> dict[str, str]:
    """Validate login form presence and email syntax."""
    errors: dict[str, str] = {}
    clean_email = (email or "").strip()

    if not clean_email or not EMAIL_REGEX.match(clean_email):
        errors["email"] = "Please enter a valid email address."
    if not password:
        errors["password"] = "Please enter your password."

    return errors


def validate_profile_update(
    name: str,
    phone: str = "",
    farm_location: str = "",
) -> dict[str, str]:
    """Validate editable farmer profile attributes."""
    errors: dict[str, str] = {}
    clean_name = (name or "").strip()
    clean_phone = (phone or "").strip()
    clean_location = (farm_location or "").strip()

    if len(clean_name) < 2 or len(clean_name) > 80:
        errors["name"] = "Full name must be between 2 and 80 characters."
    if clean_phone and not PHONE_REGEX.match(clean_phone):
        errors["phone"] = "Phone number must contain 7 to 20 valid digits or symbols (+, -, spaces)."
    if len(clean_location) > 120:
        errors["farm_location"] = "Farm location must be 120 characters or fewer."

    return errors


def validate_password_change(
    current_password: str,
    new_password: str,
    confirm_password: str,
) -> dict[str, str]:
    """Validate password update form fields."""
    errors: dict[str, str] = {}

    if not current_password:
        errors["current_password"] = "Current password is required."

    pw_error = validate_password_strength(new_password or "")
    if pw_error:
        errors["new_password"] = pw_error

    if not confirm_password or new_password != confirm_password:
        errors["confirm_password"] = "New passwords do not match."

    return errors


def validate_crop_parameters(raw_inputs: dict) -> tuple[dict[str, float] | None, dict[str, str]]:
    """Validate and parse the seven numeric soil and weather inputs for ML prediction."""
    cleaned: dict[str, float] = {}
    errors: dict[str, str] = {}

    for key, spec in CROP_PARAMETER_SPECS.items():
        raw_val = raw_inputs.get(key)
        if raw_val is None or (isinstance(raw_val, str) and raw_val.strip() == ""):
            errors[key] = f"{spec['label']} is required."
            continue

        if isinstance(raw_val, bool):
            errors[key] = f"{spec['label']} must be a numeric value."
            continue

        try:
            numeric_val = float(str(raw_val).strip())
        except (TypeError, ValueError):
            errors[key] = f"{spec['label']} must be a valid number."
            continue

        if not math.isfinite(numeric_val):
            errors[key] = f"{spec['label']} must be a finite number."
            continue

        if numeric_val < spec["min"] or numeric_val > spec["max"]:
            errors[key] = (
                f"{spec['label']} must be between {spec['min']:g} and {spec['max']:g} {spec['unit']}."
            )
            continue

        cleaned[key] = round(numeric_val, 4)

    if errors:
        return None, errors
    return cleaned, {}
