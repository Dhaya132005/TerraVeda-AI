"""Unit and error-handling tests for Stage 7 MySQL schema, repository, and backup utilities."""

import json
from pathlib import Path
from unittest.mock import patch

import pymysql
import pytest

from app import create_app
from app.repositories.mysql_repository import MySQLRepository
from database.db_config import DatabaseConnectionError, MySQLConfig
from database.migrate_json_to_mysql import backup_local_store

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "database" / "schema.sql"


class _FakeCursor:
    def __init__(self, state: dict):
        self.state = state
        self._one = None
        self._all = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql: str, params=()):
        self.state["executed"].append((sql.strip(), params))
        normalized = " ".join(sql.split()).upper()

        if self.state.get("raise_integrity") and normalized.startswith("INSERT INTO FARMERS"):
            raise pymysql.err.IntegrityError(1062, "Duplicate entry")

        if normalized.startswith("SELECT F.ID, F.NAME"):
            key = params[0]
            farmer = next(
                (
                    f
                    for f in self.state["farmers"]
                    if f["email"] == key or f["id"] == key
                ),
                None,
            )
            if farmer:
                prof = self.state["profiles"].get(farmer["id"], {})
                self._one = {**farmer, **prof}
            else:
                self._one = None
        elif normalized.startswith("INSERT INTO FARMERS"):
            fid, name, email, pw_hash, created_at, updated_at = params
            self.state["farmers"].append(
                {
                    "id": fid,
                    "name": name,
                    "email": email,
                    "password_hash": pw_hash,
                    "created_at": created_at,
                    "updated_at": updated_at,
                }
            )
        elif normalized.startswith("INSERT INTO FARMER_PROFILES") and "ON DUPLICATE KEY" not in normalized:
            fid, phone, loc, updated_at = params
            self.state["profiles"][fid] = {
                "phone": phone,
                "farm_location": loc,
                "updated_at": updated_at,
            }
        elif normalized.startswith("UPDATE FARMERS"):
            name, pw_hash, updated_at, fid = params
            for f in self.state["farmers"]:
                if f["id"] == fid:
                    f["name"] = name
                    f["password_hash"] = pw_hash
                    f["updated_at"] = updated_at
        elif "ON DUPLICATE KEY UPDATE" in normalized:
            fid, phone, loc, updated_at = params
            self.state["profiles"][fid] = {
                "phone": phone,
                "farm_location": loc,
                "updated_at": updated_at,
            }
        elif normalized.startswith("INSERT INTO PREDICTION_HISTORY"):
            (
                pid,
                fid,
                n,
                p,
                k,
                temp,
                hum,
                ph,
                rain,
                crop,
                prob,
                conf,
                alts,
                notes,
                created_at,
            ) = params
            self.state["predictions"].append(
                {
                    "id": pid,
                    "farmer_id": fid,
                    "nitrogen": n,
                    "phosphorus": p,
                    "potassium": k,
                    "temperature": temp,
                    "humidity": hum,
                    "ph": ph,
                    "rainfall": rain,
                    "recommended_crop": crop,
                    "probability": prob,
                    "confidence_pct": conf,
                    "alternatives_json": alts,
                    "distribution_notes_json": notes,
                    "created_at": created_at,
                }
            )
        elif normalized.startswith("SELECT ID, FARMER_ID, NITROGEN") and "WHERE ID = %S" in normalized:
            pid = params[0]
            self._one = next((p for p in self.state["predictions"] if p["id"] == pid), None)
        elif normalized.startswith("SELECT ID, FARMER_ID, NITROGEN") and "WHERE FARMER_ID = %S" in normalized:
            fid = params[0]
            rows = [p for p in self.state["predictions"] if p["farmer_id"] == fid]
            rows.sort(key=lambda r: r["created_at"], reverse=True)
            self._all = rows

    def fetchone(self):
        return self._one

    def fetchall(self):
        return list(self._all)


class _FakeConn:
    def __init__(self, state: dict):
        self.state = state

    def cursor(self):
        return _FakeCursor(self.state)

    def commit(self):
        self.state["commits"] += 1

    def rollback(self):
        self.state["rollbacks"] += 1

    def close(self):
        self.state["closes"] += 1


def test_schema_sql_defines_all_required_tables_and_constraints():
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS farmers" in sql
    assert "CREATE TABLE IF NOT EXISTS farmer_profiles" in sql
    assert "CREATE TABLE IF NOT EXISTS prediction_history" in sql
    assert "FOREIGN KEY (farmer_id) REFERENCES farmers (id)" in sql
    assert "UNIQUE KEY uq_farmers_email (email)" in sql
    assert "INDEX idx_prediction_farmer_created" in sql


def test_mysql_repository_crud_transactions_and_duplicate_handling():
    state = {"farmers": [], "profiles": {}, "predictions": [], "executed": [], "commits": 0, "rollbacks": 0, "closes": 0}
    cfg = MySQLConfig(host="localhost", port=3306, user="root", password="secret", database="terraveda_ai")
    repo = MySQLRepository(cfg)

    with patch("app.repositories.mysql_repository.get_mysql_connection", side_effect=lambda _c: _FakeConn(state)):
        farmer = repo.create_farmer(
            {
                "name": "Ananya Rao",
                "email": "Ananya@Farm.org",
                "phone": "+91 9876501234",
                "password_hash": "hashed_secret",
            }
        )
        assert farmer["email"] == "ananya@farm.org"
        assert state["commits"] == 1

        fetched = repo.get_farmer_by_email("ananya@farm.org")
        assert fetched["id"] == farmer["id"]
        assert fetched["phone"] == "+91 9876501234"

        updated = repo.update_farmer(farmer["id"], {"farm_location": "Pune, MH"})
        assert updated["farm_location"] == "Pune, MH"

        saved_pred = repo.save_prediction(
            {
                "farmer_id": farmer["id"],
                "recommended_crop": "rice",
                "probability": 0.96,
                "confidence_pct": 96.0,
                "alternatives": [{"crop": "rice", "probability": 0.96, "confidence_pct": 96.0}],
                "inputs": {
                    "N": 90,
                    "P": 42,
                    "K": 43,
                    "temperature": 20.88,
                    "humidity": 82.0,
                    "ph": 6.5,
                    "rainfall": 202.94,
                },
                "distribution_notes": [],
            }
        )
        assert saved_pred["recommended_crop"] == "rice"
        assert repo.get_prediction_by_id(saved_pred["id"])["inputs"]["N"] == 90.0
        assert len(repo.list_predictions_by_farmer(farmer["id"])) == 1

        state["raise_integrity"] = True
        with pytest.raises(ValueError):
            repo.create_farmer(
                {"name": "Dup", "email": "ananya@farm.org", "password_hash": "x"}
            )
        assert state["rollbacks"] == 1


def test_backup_local_store_preserves_original_files(tmp_path):
    store = tmp_path / "local_store"
    backups = tmp_path / "backups"
    store.mkdir()
    (store / "farmers.json").write_text(json.dumps([{"id": "f1"}]), encoding="utf-8")
    (store / "predictions.json").write_text(json.dumps([{"id": "p1"}]), encoding="utf-8")

    dest = backup_local_store(store_dir=store, backups_dir=backups)
    assert dest is not None
    assert (dest / "farmers.json").exists()
    assert (dest / "predictions.json").exists()
    # Originals preserved untouched
    assert (store / "farmers.json").exists()
    assert (store / "predictions.json").exists()


def test_database_connection_error_handling_does_not_leak_secrets():
    app = create_app(
        "testing",
        test_config={
            "STORAGE_BACKEND": "mysql",
            "MYSQL_PASSWORD": "super-secret-password-never-leak",
            "CSRF_ENABLED": False,
        },
    )
    client = app.test_client()

    with patch(
        "database.db_config.pymysql.connect",
        side_effect=pymysql.err.OperationalError(1045, "Access denied"),
    ):
        # Landing page remains available
        assert client.get("/").status_code == 200

        # Health endpoint degrades cleanly without leaking password
        health = client.get("/health")
        assert health.status_code == 200
        payload = health.get_json()
        assert payload["storage_backend"] == "mysql"
        assert payload["database_connected"] is False
        assert "super-secret-password" not in json.dumps(payload)

        # DB-backed route renders 503 error page gracefully
        res = client.post("/login", data={"email": "test@example.com", "password": "Password1"})
        assert res.status_code == 503
        html = res.get_data(as_text=True)
        assert "Database Connection Unavailable" in html
        assert "super-secret-password" not in html


def test_ensure_schema_strips_comments_with_semicolons(tmp_path):
    from database.db_config import ensure_schema

    schema_file = tmp_path / "schema.sql"
    schema_file.write_text(
        "-- Comment with a semicolon; should not break splitting\n"
        "CREATE TABLE IF NOT EXISTS demo_a (id INT);\n"
        "-- Another; comment\n"
        "CREATE TABLE IF NOT EXISTS demo_b (id INT);\n",
        encoding="utf-8",
    )

    executed_sql = []

    class _SchemaCursor:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, sql):
            executed_sql.append(sql)

        def fetchall(self):
            return [{"Tables_in_db": "demo_a"}, {"Tables_in_db": "demo_b"}]

    class _SchemaConn:
        def cursor(self):
            return _SchemaCursor()

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    cfg = MySQLConfig(host="localhost", port=3306, user="root", password="x", database="terraveda_ai")
    with patch("database.db_config.get_mysql_connection", return_value=_SchemaConn()):
        tables = ensure_schema(cfg, schema_path=schema_file)

    assert tables == ["demo_a", "demo_b"]
    assert executed_sql[0].startswith("CREATE TABLE IF NOT EXISTS demo_a")
    assert executed_sql[1].startswith("CREATE TABLE IF NOT EXISTS demo_b")
