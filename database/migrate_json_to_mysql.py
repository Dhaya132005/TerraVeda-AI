"""Safe backup, schema initialization, and JSON-to-MySQL migration utility."""

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from dotenv import load_dotenv

from database.db_config import MySQLConfig, check_mysql_connection, ensure_schema, get_mysql_connection

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOCAL_STORE_DIR = PROJECT_ROOT / "data" / "local_store"
BACKUPS_DIR = PROJECT_ROOT / "data" / "backups"


def _parse_iso_to_mysql_dt(iso_str: str | None) -> datetime:
    if not iso_str:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    dt = datetime.fromisoformat(iso_str)
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def backup_local_store(store_dir: Path = LOCAL_STORE_DIR, backups_dir: Path = BACKUPS_DIR) -> Path | None:
    """Create a timestamped non-destructive backup of local JSON store files."""
    farmers_file = store_dir / "farmers.json"
    predictions_file = store_dir / "predictions.json"
    if not farmers_file.exists() and not predictions_file.exists():
        return None

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest_dir = backups_dir / f"local_store_{stamp}"
    dest_dir.mkdir(parents=True, exist_ok=True)

    for src in (farmers_file, predictions_file):
        if src.exists():
            shutil.copy2(src, dest_dir / src.name)
    return dest_dir


def migrate_json_records(
    cfg: MySQLConfig,
    store_dir: Path = LOCAL_STORE_DIR,
) -> dict:
    """Idempotently migrate local JSON farmers and predictions into MySQL without overwriting."""
    farmers_file = store_dir / "farmers.json"
    predictions_file = store_dir / "predictions.json"

    farmers = json.loads(farmers_file.read_text(encoding="utf-8")) if farmers_file.exists() else []
    predictions = (
        json.loads(predictions_file.read_text(encoding="utf-8")) if predictions_file.exists() else []
    )

    backup_dir = backup_local_store(store_dir=store_dir)
    tables = ensure_schema(cfg)

    farmers_inserted = 0
    farmers_skipped = 0
    predictions_inserted = 0
    predictions_skipped = 0

    conn = get_mysql_connection(cfg)
    try:
        with conn.cursor() as cur:
            for f in farmers:
                email = f["email"].strip().lower()
                cur.execute(
                    "SELECT id FROM farmers WHERE id = %s OR email = %s LIMIT 1",
                    (f["id"], email),
                )
                if cur.fetchone():
                    farmers_skipped += 1
                    continue

                created_dt = _parse_iso_to_mysql_dt(f.get("created_at"))
                updated_dt = _parse_iso_to_mysql_dt(f.get("updated_at") or f.get("created_at"))
                cur.execute(
                    """
                    INSERT INTO farmers (id, name, email, password_hash, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (f["id"], f["name"].strip(), email, f["password_hash"], created_dt, updated_dt),
                )
                cur.execute(
                    """
                    INSERT INTO farmer_profiles (farmer_id, phone, farm_location, updated_at)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        f["id"],
                        (f.get("phone") or "").strip(),
                        (f.get("farm_location") or "").strip(),
                        updated_dt,
                    ),
                )
                farmers_inserted += 1

            for p in predictions:
                cur.execute("SELECT id FROM prediction_history WHERE id = %s LIMIT 1", (p["id"],))
                if cur.fetchone():
                    predictions_skipped += 1
                    continue

                cur.execute("SELECT id FROM farmers WHERE id = %s LIMIT 1", (p["farmer_id"],))
                if not cur.fetchone():
                    predictions_skipped += 1
                    continue

                inputs = p["inputs"]
                created_dt = _parse_iso_to_mysql_dt(p.get("created_at"))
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
                        p["id"],
                        p["farmer_id"],
                        float(inputs["N"]),
                        float(inputs["P"]),
                        float(inputs["K"]),
                        float(inputs["temperature"]),
                        float(inputs["humidity"]),
                        float(inputs["ph"]),
                        float(inputs["rainfall"]),
                        p["recommended_crop"],
                        float(p["probability"]),
                        float(p["confidence_pct"]),
                        json.dumps(p.get("alternatives", [])),
                        json.dumps(p.get("distribution_notes", [])),
                        created_dt,
                    ),
                )
                predictions_inserted += 1

            cur.execute("SELECT COUNT(*) AS cnt FROM farmers")
            mysql_farmers_total = int(cur.fetchone()["cnt"])
            cur.execute("SELECT COUNT(*) AS cnt FROM farmer_profiles")
            mysql_profiles_total = int(cur.fetchone()["cnt"])
            cur.execute("SELECT COUNT(*) AS cnt FROM prediction_history")
            mysql_predictions_total = int(cur.fetchone()["cnt"])

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        "backup_dir": str(backup_dir) if backup_dir else None,
        "tables": tables,
        "source_farmers": len(farmers),
        "source_predictions": len(predictions),
        "farmers_inserted": farmers_inserted,
        "farmers_skipped": farmers_skipped,
        "predictions_inserted": predictions_inserted,
        "predictions_skipped": predictions_skipped,
        "mysql_counts": {
            "farmers": mysql_farmers_total,
            "farmer_profiles": mysql_profiles_total,
            "prediction_history": mysql_predictions_total,
        },
    }


if __name__ == "__main__":
    load_dotenv(PROJECT_ROOT / ".env")
    cfg = MySQLConfig.from_env()
    ok, msg = check_mysql_connection(cfg)
    print("Connection Check:", msg)
    if not ok:
        print(
            "Action required: Set your local MySQL password in .env (MYSQL_PASSWORD=...) "
            "and re-run: .\\.venv\\Scripts\\python.exe -m database.migrate_json_to_mysql"
        )
        raise SystemExit(1)

    report = migrate_json_records(cfg)
    print("Backup Directory:", report["backup_dir"])
    print("Tables Present  :", report["tables"])
    print(
        f"Farmers Migrated: +{report['farmers_inserted']} inserted, "
        f"{report['farmers_skipped']} skipped (source={report['source_farmers']})"
    )
    print(
        f"Predictions Migr: +{report['predictions_inserted']} inserted, "
        f"{report['predictions_skipped']} skipped (source={report['source_predictions']})"
    )
    print("MySQL Totals    :", report["mysql_counts"])
