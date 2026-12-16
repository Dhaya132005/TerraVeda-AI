"""MySQL connection management, schema initialization, and error abstractions."""

from dataclasses import dataclass
import os
from pathlib import Path

import pymysql
from pymysql.cursors import DictCursor

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class DatabaseConnectionError(RuntimeError):
    """Raised when MySQL cannot be reached or authentication fails."""


class DatabaseOperationError(RuntimeError):
    """Raised when an unexpected MySQL query/transaction error occurs."""


@dataclass(frozen=True)
class MySQLConfig:
    """Connection parameters loaded strictly from environment or Flask config."""

    host: str
    port: int
    user: str
    password: str
    database: str
    connect_timeout: int = 5

    @classmethod
    def from_env(cls) -> "MySQLConfig":
        return cls(
            host=os.environ.get("MYSQL_HOST", "localhost"),
            port=int(os.environ.get("MYSQL_PORT", "3306")),
            user=os.environ.get("MYSQL_USER", "root"),
            password=os.environ.get("MYSQL_PASSWORD", ""),
            database=os.environ.get("MYSQL_DATABASE", "terraveda_ai"),
            connect_timeout=int(os.environ.get("MYSQL_CONNECT_TIMEOUT", "5")),
        )

    @classmethod
    def from_mapping(cls, mapping: dict) -> "MySQLConfig":
        return cls(
            host=str(mapping.get("MYSQL_HOST", "localhost")),
            port=int(mapping.get("MYSQL_PORT", 3306)),
            user=str(mapping.get("MYSQL_USER", "root")),
            password=str(mapping.get("MYSQL_PASSWORD", "")),
            database=str(mapping.get("MYSQL_DATABASE", "terraveda_ai")),
            connect_timeout=int(mapping.get("MYSQL_CONNECT_TIMEOUT", 5)),
        )


def get_mysql_connection(cfg: MySQLConfig) -> pymysql.connections.Connection:
    """Open a parameterized UTF-8 MySQL connection with DictCursor."""
    try:
        return pymysql.connect(
            host=cfg.host,
            port=cfg.port,
            user=cfg.user,
            password=cfg.password,
            database=cfg.database,
            connect_timeout=cfg.connect_timeout,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
        )
    except pymysql.MySQLError as exc:
        code = exc.args[0] if exc.args else "unknown"
        raise DatabaseConnectionError(
            f"Unable to connect to MySQL database '{cfg.database}' on {cfg.host}:{cfg.port} (code: {code})."
        ) from exc


def ensure_schema(cfg: MySQLConfig, schema_path: Path = SCHEMA_PATH) -> list[str]:
    """Execute idempotent CREATE TABLE IF NOT EXISTS statements from schema.sql."""
    raw_lines = schema_path.read_text(encoding="utf-8").splitlines()
    sql_without_comments = "\n".join(
        line for line in raw_lines if not line.lstrip().startswith("--")
    )
    statements = [stmt.strip() for stmt in sql_without_comments.split(";") if stmt.strip()]

    conn = get_mysql_connection(cfg)
    try:
        with conn.cursor() as cur:
            for statement in statements:
                cur.execute(statement)
            cur.execute("SHOW TABLES")
            tables = [next(iter(row.values())) for row in cur.fetchall()]
        conn.commit()
        return tables
    except pymysql.MySQLError as exc:
        conn.rollback()
        code = exc.args[0] if exc.args else "unknown"
        raise DatabaseOperationError(
            f"Failed to initialize MySQL schema tables (MySQL error {code})."
        ) from exc
    finally:
        conn.close()


def check_mysql_connection(cfg: MySQLConfig) -> tuple[bool, str]:
    """Verify MySQL reachability and credentials without exposing sensitive values."""
    try:
        conn = get_mysql_connection(cfg)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT DATABASE() AS db_name, VERSION() AS version")
                info = cur.fetchone() or {}
            return True, f"Connected to {info.get('db_name')} (MySQL {info.get('version')})"
        finally:
            conn.close()
    except DatabaseConnectionError as exc:
        return False, str(exc)
