"""Integration tests for Stage 3 farmer registration, login, logout, CSRF, and profile."""

import re

from app import create_app


def _extract_csrf_token(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None, "CSRF token hidden input not found in form HTML"
    return match.group(1)


def test_auth_pages_render_and_profile_requires_login(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()

    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200

    res = client.get("/profile")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_csrf_protects_post_endpoints(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()

    res = client.post(
        "/register",
        data={"name": "Test Farmer", "email": "t@example.com", "password": "Password1", "confirm_password": "Password1"},
    )
    assert res.status_code == 403


def test_full_registration_logout_login_and_profile_flow(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()

    # 1. Register new farmer
    reg_page = client.get("/register").get_data(as_text=True)
    csrf = _extract_csrf_token(reg_page)

    reg_res = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "Suresh Verma",
            "email": "suresh@farm.org",
            "phone": "+91 9811122233",
            "password": "SoilWatch2026",
            "confirm_password": "SoilWatch2026",
        },
        follow_redirects=True,
    )
    assert reg_res.status_code == 200
    assert "Suresh Verma" in reg_res.get_data(as_text=True)

    # 2. Navigate to profile and update farmer profile details
    profile_page = client.get("/profile").get_data(as_text=True)
    assert "suresh@farm.org" in profile_page
    csrf_profile = _extract_csrf_token(profile_page)
    upd_res = client.post(
        "/profile",
        data={
            "csrf_token": csrf_profile,
            "action": "update_profile",
            "name": "Suresh K. Verma",
            "phone": "+91 9811199900",
            "farm_location": "Indore, MP",
        },
        follow_redirects=True,
    )
    assert upd_res.status_code == 200
    upd_html = upd_res.get_data(as_text=True)
    assert "Suresh K. Verma" in upd_html
    assert "Indore, MP" in upd_html

    # 3. Change password
    csrf_pw = _extract_csrf_token(upd_html)
    pw_res = client.post(
        "/profile",
        data={
            "csrf_token": csrf_pw,
            "action": "change_password",
            "current_password": "SoilWatch2026",
            "new_password": "HarvestTime2027",
            "confirm_password": "HarvestTime2027",
        },
        follow_redirects=True,
    )
    assert pw_res.status_code == 200
    assert "password has been updated" in pw_res.get_data(as_text=True).lower()

    # 4. Logout clears session
    csrf_logout = _extract_csrf_token(pw_res.get_data(as_text=True))
    logout_res = client.post("/logout", data={"csrf_token": csrf_logout}, follow_redirects=True)
    assert logout_res.status_code == 200
    assert "signed out" in logout_res.get_data(as_text=True).lower()
    assert client.get("/profile").status_code == 302

    # 5. Old password fails, new password succeeds, and external next URL is blocked
    login_html = client.get("/login?next=https://evil.example").get_data(as_text=True)
    csrf_login = _extract_csrf_token(login_html)

    bad_login = client.post(
        "/login",
        data={
            "csrf_token": csrf_login,
            "email": "suresh@farm.org",
            "password": "SoilWatch2026",
            "next": "https://evil.example",
        },
    )
    assert bad_login.status_code == 200
    assert "Invalid email or password" in bad_login.get_data(as_text=True)

    good_login = client.post(
        "/login",
        data={
            "csrf_token": csrf_login,
            "email": "suresh@farm.org",
            "password": "HarvestTime2027",
            "next": "https://evil.example",
        },
    )
    assert good_login.status_code == 302
    assert good_login.headers["Location"].endswith("/dashboard")


def test_duplicate_email_registration_shows_error(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()

    csrf1 = _extract_csrf_token(client.get("/register").get_data(as_text=True))
    client.post(
        "/register",
        data={
            "csrf_token": csrf1,
            "name": "Farmer One",
            "email": "dup@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    # Logout first
    csrf_out = _extract_csrf_token(client.get("/profile").get_data(as_text=True))
    client.post("/logout", data={"csrf_token": csrf_out})

    csrf2 = _extract_csrf_token(client.get("/register").get_data(as_text=True))
    dup_res = client.post(
        "/register",
        data={
            "csrf_token": csrf2,
            "name": "Farmer Two",
            "email": "DUP@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert dup_res.status_code == 200
    assert "already exists" in dup_res.get_data(as_text=True)
