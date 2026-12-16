"""Application configuration classes for Development, Testing, and Production."""

from datetime import timedelta
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration shared across all environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-botanical-luxury-secret-change-in-prod")
    ML_ARTIFACTS_DIR = BASE_DIR / "ml" / "artifacts"
    ML_MODEL_PATH = ML_ARTIFACTS_DIR / "crop_rf_model.joblib"
    ML_METADATA_PATH = ML_ARTIFACTS_DIR / "crop_metadata.json"
    ML_PROFILES_PATH = ML_ARTIFACTS_DIR / "crop_profiles.json"
    LOCAL_STORE_DIR = BASE_DIR / "data" / "local_store"

    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "mysql").strip().lower()
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "terraveda_ai")
    MYSQL_CONNECT_TIMEOUT = int(os.environ.get("MYSQL_CONNECT_TIMEOUT", "5"))

    CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    JSON_SORT_KEYS = False


class DevelopmentConfig(Config):
    """Configuration for local development."""

    DEBUG = True


class TestingConfig(Config):
    """Configuration for automated pytest runs."""

    TESTING = True
    DEBUG = False
    STORAGE_BACKEND = "json"


class ProductionConfig(Config):
    """Configuration for production deployment."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True


CONFIG_BY_NAME = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
