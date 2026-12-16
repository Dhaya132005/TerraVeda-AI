"""Live MySQL integration tests against terraveda_ai (runs when local MySQL creds are configured)."""

import re
import uuid

import pytest

from app import create_app
from database.db_config import MySQLConfig, check_mysql_connection, ensure_schema, get_mysql_connection


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def test_live_mysql_end_to_end_when_configured():
    cfg = MySQLConfig.from_env()
    ok, msg = check_mysql_connection(cfg)
    if not ok:
        pytest.skip(f"Live MySQL connection unavailable with current .env ({msg})")

    tables = ensure_schema(cfg)
    assert {"farmers", "farmer_profiles", "prediction_history"}.issubset(set(tables))

    app = create_app(
        "testing",
        test_config={
            "STORAGE_BACKEND": "mysql",
            "MYSQL_HOST": cfg.host,
            "MYSQL_PORT": cfg.port,
            "MYSQL_USER": cfg.user,
            "MYSQL_PASSWORD": cfg.password,
            "MYSQL_DATABASE": cfg.database,
        },
    )
    client = app.test_client()

    suffix = uuid.uuid4().hex[:8]
    email1 = f"mysql_test_{suffix}_1@terraveda.test"
    email2 = f"mysql_test_{suffix}_2@terraveda.test"
    created_emails = [email1, email2]

    try:
        # 1. Health check reports live MySQL connection
        health = client.get("/health").get_json()
        assert health["database_connected"] is True
        assert health["storage_backend"] == "mysql"

        # 2. Registration -> Dashboard
        reg_html = client.get("/register").get_data(as_text=True)
        res = client.post(
            "/register",
            data={
                "csrf_token": _extract_csrf(reg_html),
                "name": "MySQL Farmer One",
                "email": email1,
                "phone": "+91 9800011122",
                "password": "MySQLPass2026",
                "confirm_password": "MySQLPass2026",
            },
            follow_redirects=True,
        )
        assert res.status_code == 200
        assert "Welcome back, MySQL Farmer One" in res.get_data(as_text=True)

        # 3. Profile update
        prof_html = client.get("/profile").get_data(as_text=True)
        upd = client.post(
            "/profile",
            data={
                "csrf_token": _extract_csrf(prof_html),
                "action": "update_profile",
                "name": "MySQL Farmer Updated",
                "phone": "+91 9800099988",
                "farm_location": "Coimbatore, TN",
            },
            follow_redirects=True,
        )
        assert "Coimbatore, TN" in upd.get_data(as_text=True)

        # 4. Prediction save -> Result -> Dashboard -> History
        pred_page = client.get("/predict").get_data(as_text=True)
        pred_res = client.post(
            "/predict",
            data={
                "csrf_token": _extract_csrf(pred_page),
                "N": "90",
                "P": "42",
                "K": "43",
                "ph": "6.5",
                "temperature": "20.88",
                "humidity": "82.0",
                "rainfall": "202.94",
            },
        )
        assert pred_res.status_code == 302
        result_url = pred_res.headers["Location"]
        assert "Rice" in client.get(result_url).get_data(as_text=True)
        assert "Rice" in client.get("/dashboard").get_data(as_text=True)
        assert result_url in client.get("/history?q=Oryza").get_data(as_text=True)

        # 5. Logout & Farmer isolation
        out_csrf = _extract_csrf(client.get("/profile").get_data(as_text=True))
        client.post("/logout", data={"csrf_token": out_csrf})

        reg2_html = client.get("/register").get_data(as_text=True)
        client.post(
            "/register",
            data={
                "csrf_token": _extract_csrf(reg2_html),
                "name": "MySQL Farmer Two",
                "email": email2,
                "password": "MySQLPass2026",
                "confirm_password": "MySQLPass2026",
            },
        )
        assert client.get(result_url).status_code == 404
        assert "Your Prediction History Is Empty" in client.get("/history").get_data(as_text=True)
    finally:
        conn = get_mysql_connection(cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM farmers WHERE email IN (%s, %s)",
                    tuple(created_emails),
                )
            conn.commit()
        finally:
            conn.close()
