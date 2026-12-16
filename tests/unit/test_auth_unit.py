"""Unit tests for Stage 3 validators, repository, auth service, and security helpers."""

import pytest

from app.repositories.json_repository import JsonRepository
from app.services.auth_service import AuthService
from app.utils.decorators import is_safe_redirect_url
from app.utils.validators import (
    validate_login,
    validate_password_change,
    validate_profile_update,
    validate_registration,
)


def test_registration_validation_cases():
    assert validate_registration("Aarav Patel", "aarav@example.com", "Harvest2026", "Harvest2026", "+91 9876543210") == {}
    assert validate_registration("Aarav Patel", "aarav@example.com", "Harvest2026", "Harvest2026", "") == {}

    errs = validate_registration("A", "bad-email", "short", "mismatch", "abc")
    assert "name" in errs
    assert "email" in errs
    assert "password" in errs
    assert "confirm_password" in errs
    assert "phone" in errs


def test_login_and_profile_validation_cases():
    assert validate_login("farmer@example.com", "Secret123") == {}
    assert "email" in validate_login("not-an-email", "")
    assert "password" in validate_login("not-an-email", "")

    assert validate_profile_update("Meera Devi", "+91 9822011223", "Pune, Maharashtra") == {}
    assert "name" in validate_profile_update("X", "", "")
    assert "phone" in validate_profile_update("Meera Devi", "bad-phone", "")

    assert validate_password_change("OldPass123", "NewPass456", "NewPass456") == {}
    pw_errs = validate_password_change("", "weak", "different")
    assert "current_password" in pw_errs
    assert "new_password" in pw_errs
    assert "confirm_password" in pw_errs


def test_json_repository_crud_and_uniqueness(tmp_path):
    repo = JsonRepository(tmp_path)
    created = repo.create_farmer(
        {
            "name": "Ravi Kumar",
            "email": "Ravi@Example.COM ",
            "phone": "9876543210",
            "password_hash": "hashed_pw",
        }
    )
    assert created["email"] == "ravi@example.com"
    assert repo.get_farmer_by_email("ravi@example.com")["id"] == created["id"]
    assert repo.get_farmer_by_id(created["id"])["name"] == "Ravi Kumar"

    with pytest.raises(ValueError):
        repo.create_farmer(
            {
                "name": "Duplicate",
                "email": "ravi@example.com",
                "password_hash": "other",
            }
        )

    updated = repo.update_farmer(created["id"], {"farm_location": "Nashik"})
    assert updated["farm_location"] == "Nashik"


def test_auth_service_hashing_sanitization_and_password_change(tmp_path):
    repo = JsonRepository(tmp_path)
    service = AuthService(repo)

    farmer, errs = service.register_farmer(
        "Kavita Rao",
        "kavita@example.com",
        "CropSafe99",
        "CropSafe99",
        "",
    )
    assert errs == {}
    assert farmer is not None
    assert "password_hash" not in farmer

    stored = repo.get_farmer_by_email("kavita@example.com")
    assert stored["password_hash"] != "CropSafe99"

    authed, auth_errs = service.authenticate_farmer("kavita@example.com", "CropSafe99")
    assert auth_errs == {}
    assert authed["id"] == farmer["id"]

    failed, fail_errs = service.authenticate_farmer("kavita@example.com", "WrongPass1")
    assert failed is None
    assert "form" in fail_errs

    ok_bad, bad_pw_errs = service.change_password(farmer["id"], "WrongOld1", "NewCrop88", "NewCrop88")
    assert ok_bad is False
    assert "current_password" in bad_pw_errs

    ok_good, good_pw_errs = service.change_password(farmer["id"], "CropSafe99", "NewCrop88", "NewCrop88")
    assert ok_good is True
    assert good_pw_errs == {}

    reauthed, _ = service.authenticate_farmer("kavita@example.com", "NewCrop88")
    assert reauthed is not None


def test_safe_redirect_url_blocks_external_targets():
    assert is_safe_redirect_url("/profile") is True
    assert is_safe_redirect_url("/login?next=/profile") is True
    assert is_safe_redirect_url("https://evil.example/phish") is False
    assert is_safe_redirect_url("//evil.example/phish") is False
    assert is_safe_redirect_url("") is False
