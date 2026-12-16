"""Repository package selecting MySQL or JSON storage based on configuration."""

from pathlib import Path

from app.repositories.base_repository import BaseRepository
from app.repositories.json_repository import JsonRepository
from app.repositories.mysql_repository import MySQLRepository
from database.db_config import MySQLConfig


def get_repository(config: dict) -> BaseRepository:
    """Return the configured repository implementation ('mysql' or 'json')."""
    backend = str(config.get("STORAGE_BACKEND", "mysql")).strip().lower()
    if backend == "mysql":
        return MySQLRepository(MySQLConfig.from_mapping(config))
    return JsonRepository(store_dir=Path(config["LOCAL_STORE_DIR"]))
