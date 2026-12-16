"""Thread-safe JSON file repository used prior to final-stage MySQL integration."""

from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
import uuid

from app.repositories.base_repository import BaseRepository


class JsonRepository(BaseRepository):
    """Stores farmer and prediction records in structured JSON files with atomic writes."""

    def __init__(self, store_dir: Path) -> None:
        self.store_dir = Path(store_dir)
        self.farmers_file = self.store_dir / "farmers.json"
        self.predictions_file = self.store_dir / "predictions.json"
        self._lock = threading.Lock()
        self._ensure_file(self.farmers_file)
        self._ensure_file(self.predictions_file)

    def _ensure_file(self, file_path: Path) -> None:
        self.store_dir.mkdir(parents=True, exist_ok=True)
        if not file_path.exists():
            file_path.write_text("[]", encoding="utf-8")

    def _read_collection(self, file_path: Path) -> list[dict]:
        self._ensure_file(file_path)
        raw = file_path.read_text(encoding="utf-8").strip()
        return json.loads(raw) if raw else []

    def _write_collection(self, file_path: Path, records: list[dict]) -> None:
        tmp_path = file_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
        tmp_path.replace(file_path)

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    def create_farmer(self, farmer_data: dict) -> dict:
        normalized_email = self._normalize_email(farmer_data["email"])
        now_iso = datetime.now(timezone.utc).isoformat()

        with self._lock:
            farmers = self._read_collection(self.farmers_file)
            if any(f["email"] == normalized_email for f in farmers):
                raise ValueError("An account with this email already exists.")

            record = {
                "id": str(uuid.uuid4()),
                "name": farmer_data["name"].strip(),
                "email": normalized_email,
                "phone": (farmer_data.get("phone") or "").strip(),
                "farm_location": (farmer_data.get("farm_location") or "").strip(),
                "password_hash": farmer_data["password_hash"],
                "created_at": now_iso,
                "updated_at": now_iso,
            }
            farmers.append(record)
            self._write_collection(self.farmers_file, farmers)
            return deepcopy(record)

    def get_farmer_by_email(self, email: str) -> dict | None:
        normalized_email = self._normalize_email(email)
        with self._lock:
            farmers = self._read_collection(self.farmers_file)
            for farmer in farmers:
                if farmer["email"] == normalized_email:
                    return deepcopy(farmer)
        return None

    def get_farmer_by_id(self, farmer_id: str) -> dict | None:
        with self._lock:
            farmers = self._read_collection(self.farmers_file)
            for farmer in farmers:
                if farmer["id"] == farmer_id:
                    return deepcopy(farmer)
        return None

    def update_farmer(self, farmer_id: str, updates: dict) -> dict | None:
        with self._lock:
            farmers = self._read_collection(self.farmers_file)
            for idx, farmer in enumerate(farmers):
                if farmer["id"] == farmer_id:
                    updated = dict(farmer)
                    for key in ("name", "phone", "farm_location", "password_hash"):
                        if key in updates and updates[key] is not None:
                            val = updates[key]
                            updated[key] = (
                                val.strip() if isinstance(val, str) and key != "password_hash" else val
                            )
                    updated["updated_at"] = datetime.now(timezone.utc).isoformat()
                    farmers[idx] = updated
                    self._write_collection(self.farmers_file, farmers)
                    return deepcopy(updated)
        return None

    def save_prediction(self, prediction_data: dict) -> dict:
        now_iso = datetime.now(timezone.utc).isoformat()
        record = {
            "id": str(uuid.uuid4()),
            "farmer_id": prediction_data["farmer_id"],
            "recommended_crop": prediction_data["recommended_crop"],
            "probability": float(prediction_data["probability"]),
            "confidence_pct": float(prediction_data["confidence_pct"]),
            "alternatives": prediction_data.get("alternatives", []),
            "inputs": prediction_data["inputs"],
            "distribution_notes": prediction_data.get("distribution_notes", []),
            "created_at": now_iso,
        }
        with self._lock:
            predictions = self._read_collection(self.predictions_file)
            predictions.append(record)
            self._write_collection(self.predictions_file, predictions)
            return deepcopy(record)

    def get_prediction_by_id(self, prediction_id: str) -> dict | None:
        with self._lock:
            predictions = self._read_collection(self.predictions_file)
            for pred in predictions:
                if pred["id"] == prediction_id:
                    return deepcopy(pred)
        return None

    def list_predictions_by_farmer(self, farmer_id: str) -> list[dict]:
        with self._lock:
            predictions = self._read_collection(self.predictions_file)
            owned = [deepcopy(p) for p in predictions if p["farmer_id"] == farmer_id]
        owned.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return owned
