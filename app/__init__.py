"""Flask application factory."""

import json
import os
from pathlib import Path

from flask import Flask, g, render_template, session

from app.repositories import get_repository
from app.services.auth_service import AuthService
from app.services.crop_knowledge_service import CropKnowledgeService
from app.services.ml_service import CropMLService
from app.utils.csrf import get_csrf_token, validate_csrf_token
from config import CONFIG_BY_NAME
from database.db_config import (
    DatabaseConnectionError,
    DatabaseOperationError,
    MySQLConfig,
    ensure_schema,
)


def _load_ml_metadata(metadata_path: Path) -> dict:
    """Load genuine trained model metadata if present on disk."""
    if metadata_path.exists():
        return json.loads(metadata_path.read_text(encoding="utf-8"))
    return {}


def create_app(config_name: str | None = None, test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    resolved_env = config_name or os.environ.get("FLASK_ENV", "development")
    config_cls = CONFIG_BY_NAME.get(resolved_env, CONFIG_BY_NAME["development"])

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_cls)
    if test_config:
        app.config.update(test_config)

    app.config["ML_METADATA"] = _load_ml_metadata(Path(app.config["ML_METADATA_PATH"]))
    app.extensions["repository"] = get_repository(app.config)

    if (
        str(app.config.get("STORAGE_BACKEND", "")).lower() == "mysql"
        and not app.config.get("TESTING", False)
    ):
        try:
            ensure_schema(MySQLConfig.from_mapping(app.config))
        except (DatabaseConnectionError, DatabaseOperationError) as exc:
            app.logger.warning("MySQL schema check skipped at startup: %s", exc)

    model_path = Path(app.config["ML_MODEL_PATH"])
    metadata_path = Path(app.config["ML_METADATA_PATH"])
    profiles_path = Path(app.config["ML_PROFILES_PATH"])

    app.extensions["ml_service"] = (
        CropMLService(model_path, metadata_path)
        if model_path.exists() and metadata_path.exists()
        else None
    )
    app.extensions["crop_knowledge"] = (
        CropKnowledgeService(profiles_path)
        if profiles_path.exists()
        else None
    )

    @app.before_request
    def _protect_and_load_user():
        validate_csrf_token()
        user_id = session.get("user_id")
        if user_id:
            auth_service = AuthService(app.extensions["repository"])
            g.user = auth_service.get_farmer_profile(user_id)
            if g.user is None:
                session.pop("user_id", None)
        else:
            g.user = None

    @app.context_processor
    def _inject_template_globals():
        return {
            "csrf_token": get_csrf_token,
            "current_user": getattr(g, "user", None),
        }

    # Register blueprints
    from app.routes.main_routes import main_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.crop_routes import crop_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(crop_bp)

    # Register error handlers
    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def page_not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(_error):
        return render_template("errors/500.html"), 500

    @app.errorhandler(DatabaseConnectionError)
    @app.errorhandler(DatabaseOperationError)
    def database_error(exc):
        app.logger.error("Database error: %s", exc)
        return render_template("errors/503.html"), 503

    return app
