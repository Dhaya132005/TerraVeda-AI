"""MySQL implementation of BaseRepository using parameterized PyMySQL queries."""

from datetime import datetime, timezone
import json
import uuid

import pymysql

from app.repositories.base_repository import BaseRepository
from database.db_config import (
    DatabaseConnectionError,
    DatabaseOperationError,
    MySQLConfig,
    get_mysql_connection,
)


def _utc_now_naive() -> datetime:
    """Return current UTC timestamp normalized for MySQL DATETIME(6)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _dt_to_iso_utc(dt_val) -> str:
    """Convert MySQL DATETIME/string into ISO-8601 UTC string matching existing services."""
    if dt_val is None:
        return ""
    if isinstance(dt_val, str):
        return dt_val
    if dt_val.tzinfo is None:
        return dt_val.replace(tzinfo=timezone.utc).isoformat()
    return dt_val.astimezone(timezone.utc).isoformat()


def _parse_json_field(raw_val) -> list:
    if isinstance(raw_val, list):
        return raw_val
    if isinstance(raw_val, (str, bytes)):
        return json.loads(raw_val) if raw_val else []
    return []


class MySQLRepository(BaseRepository):
    """Stores farmer accounts, profiles, and prediction history in MySQL."""

    def __init__(self, cfg: MySQLConfig) -> None:
        self.cfg = cfg

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    @staticmethod
    def _map_farmer_row(row: dict | None) -> dict | None:
        if not row:
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "phone": row.get("phone") or "",
            "farm_location": row.get("farm_location") or "",
            "password_hash": row["password_hash"],
            "created_at": _dt_to_iso_utc(row.get("created_at")),
            "updated_at": _dt_to_iso_utc(row.get("updated_at")),
        }

    @staticmethod
    def _map_prediction_row(row: dict | None) -> dict | None:
        if not row:
            return None
        return {
            "id": row["id"],
            "farmer_id": row["farmer_id"],
            "recommended_crop": row["recommended_crop"],
            "probability": float(row["probability"]),
            "confidence_pct": float(row["confidence_pct"]),
            "alternatives": _parse_json_field(row.get("alternatives_json")),
            "inputs": {
                "N": float(row["nitrogen"]),
                "P": float(row["phosphorus"]),
                "K": float(row["potassium"]),
                "temperature": float(row["temperature"]),
                "humidity": float(row["humidity"]),
                "ph": float(row["ph"]),
                "rainfall": float(row["rainfall"]),
            },
            "distribution_notes": _parse_json_field(row.get("distribution_notes_json")),
            "created_at": _dt_to_iso_utc(row.get("created_at")),
        }

    def create_farmer(self, farmer_data: dict) -> dict:
        farmer_id = farmer_data.get("id") or str(uuid.uuid4())
        name = farmer_data["name"].strip()
        email = self._normalize_email(farmer_data["email"])
        phone = (farmer_data.get("phone") or "").strip()
        farm_location = (farmer_data.get("farm_location") or "").strip()
        password_hash = farmer_data["password_hash"]
        now_dt = _utc_now_naive()

        conn = get_mysql_connection(self.cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO farmers (id, name, email, password_hash, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (farmer_id, name, email, password_hash, now_dt, now_dt),
                )
                cur.execute(
                    """
                    INSERT INTO farmer_profiles (farmer_id, phone, farm_location, updated_at)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (farmer_id, phone, farm_location, now_dt),
                )
            conn.commit()
            return {
                "id": farmer_id,
                "name": name,
                "email": email,
                "phone": phone,
                "farm_location": farm_location,
                "password_hash": password_hash,
                "created_at": _dt_to_iso_utc(now_dt),
                "updated_at": _dt_to_iso_utc(now_dt),
            }
        except pymysql.err.IntegrityError as exc:
            conn.rollback()
            if exc.args and exc.args[0] == 1062:
                raise ValueError("An account with this email already exists.") from exc
            raise DatabaseOperationError("Database integrity error while creating farmer.") from exc
        except pymysql.MySQLError as exc:
            conn.rollback()
            raise DatabaseOperationError("Failed to create farmer record in MySQL.") from exc
        finally:
            conn.close()

    def get_farmer_by_email(self, email: str) -> dict | None:
        normalized_email = self._normalize_email(email)
        conn = get_mysql_connection(self.cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT f.id, f.name, f.email, f.password_hash, f.created_at, f.updated_at,
                           COALESCE(fp.phone, '') AS phone,
                           COALESCE(fp.farm_location, '') AS farm_location
                    FROM farmers f
                    LEFT JOIN farmer_profiles fp ON fp.farmer_id = f.id
                    WHERE f.email = %s
                    LIMIT 1
                    """,
                    (normalized_email,),
                )
                row = cur.fetchone()
            return self._map_farmer_row(row)
        except pymysql.MySQLError as exc:
            raise DatabaseOperationError("Failed to look up farmer by email.") from exc
        finally:
            conn.close()

    def get_farmer_by_id(self, farmer_id: str) -> dict | None:
        conn = get_mysql_connection(self.cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT f.id, f.name, f.email, f.password_hash, f.created_at, f.updated_at,
                           COALESCE(fp.phone, '') AS phone,
                           COALESCE(fp.farm_location, '') AS farm_location
                    FROM farmers f
                    LEFT JOIN farmer_profiles fp ON fp.farmer_id = f.id
                    WHERE f.id = %s
                    LIMIT 1
                    """,
                    (farmer_id,),
                )
                row = cur.fetchone()
            return self._map_farmer_row(row)
        except pymysql.MySQLError as exc:
            raise DatabaseOperationError("Failed to look up farmer by ID.") from exc
        finally:
            conn.close()

    def update_farmer(self, farmer_id: str, updates: dict) -> dict | None:
        existing = self.get_farmer_by_id(farmer_id)
        if not existing:
            return None

        new_name = updates["name"].strip() if updates.get("name") is not None else existing["name"]
        new_hash = updates["password_hash"] if updates.get("password_hash") is not None else existing["password_hash"]
        new_phone = updates["phone"].strip() if updates.get("phone") is not None else existing["phone"]
        new_loc = (
            updates["farm_location"].strip()
            if updates.get("farm_location") is not None
            else existing["farm_location"]
        )
        now_dt = _utc_now_naive()

        conn = get_mysql_connection(self.cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE farmers
                    SET name = %s, password_hash = %s, updated_at = %s
                    WHERE id = %s
                    """,
                    (new_name, new_hash, now_dt, farmer_id),
                )
                cur.execute(
                    """
                    INSERT INTO farmer_profiles (farmer_id, phone, farm_location, updated_at)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        phone = VALUES(phone),
                        farm_location = VALUES(farm_location),
                        updated_at = VALUES(updated_at)
                    """,
                    (farmer_id, new_phone, new_loc, now_dt),
                )
            conn.commit()
            return self.get_farmer_by_id(farmer_id)
        except pymysql.MySQLError as exc:
            conn.rollback()
            raise DatabaseOperationError("Failed to update farmer profile in MySQL.") from exc
        finally:
            conn.close()

    def save_prediction(self, prediction_data: dict) -> dict:
        pred_id = prediction_data.get("id") or str(uuid.uuid4())
        inputs = prediction_data["inputs"]
        alternatives = prediction_data.get("alternatives", [])
        notes = prediction_data.get("distribution_notes", [])
        now_dt = _utc_now_naive()

        conn = get_mysql_connection(self.cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO prediction_history (
                        id, farmer_id, nitrogen, phosphorus, potassium,
                        temperature, humidity, ph, rainfall,
                        recommended_crop, probability, confidence_pct,
                        alternatives_json, distribution_notes_json, created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        pred_id,
                        prediction_data["farmer_id"],
                        float(inputs["N"]),
                        float(inputs["P"]),
                        float(inputs["K"]),
                        float(inputs["temperature"]),
                        float(inputs["humidity"]),
                        float(inputs["ph"]),
                        float(inputs["rainfall"]),
                        prediction_data["recommended_crop"],
                        float(prediction_data["probability"]),
                        float(prediction_data["confidence_pct"]),
                        json.dumps(alternatives),
                        json.dumps(notes),
                        now_dt,
                    ),
                )
            conn.commit()
            return {
                "id": pred_id,
                "farmer_id": prediction_data["farmer_id"],
                "recommended_crop": prediction_data["recommended_crop"],
                "probability": float(prediction_data["probability"]),
                "confidence_pct": float(prediction_data["confidence_pct"]),
                "alternatives": alternatives,
                "inputs": {k: float(v) for k, v in inputs.items()},
                "distribution_notes": notes,
                "created_at": _dt_to_iso_utc(now_dt),
            }
        except pymysql.MySQLError as exc:
            conn.rollback()
            raise DatabaseOperationError("Failed to save crop prediction in MySQL.") from exc
        finally:
            conn.close()

    def get_prediction_by_id(self, prediction_id: str) -> dict | None:
        conn = get_mysql_connection(self.cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, farmer_id, nitrogen, phosphorus, potassium,
                           temperature, humidity, ph, rainfall,
                           recommended_crop, probability, confidence_pct,
                           alternatives_json, distribution_notes_json, created_at
                    FROM prediction_history
                    WHERE id = %s
                    LIMIT 1
                    """,
                    (prediction_id,),
                )
                row = cur.fetchone()
            return self._map_prediction_row(row)
        except pymysql.MySQLError as exc:
            raise DatabaseOperationError("Failed to retrieve prediction by ID.") from exc
        finally:
            conn.close()

    def list_predictions_by_farmer(self, farmer_id: str) -> list[dict]:
        conn = get_mysql_connection(self.cfg)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, farmer_id, nitrogen, phosphorus, potassium,
                           temperature, humidity, ph, rainfall,
                           recommended_crop, probability, confidence_pct,
                           alternatives_json, distribution_notes_json, created_at
                    FROM prediction_history
                    WHERE farmer_id = %s
                    ORDER BY created_at DESC
                    """,
                    (farmer_id,),
                )
                rows = cur.fetchall()
            return [self._map_prediction_row(row) for row in rows]
        except pymysql.MySQLError as exc:
            raise DatabaseOperationError("Failed to list farmer prediction history.") from exc
        finally:
            conn.close()
