"""Public routes for the landing page and application health endpoint."""

from flask import Blueprint, current_app, jsonify, render_template

from database.db_config import MySQLConfig, check_mysql_connection

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    """Render the Botanical Luxury landing page with live ML metadata."""
    ml_metadata = current_app.config.get("ML_METADATA", {})
    metrics = ml_metadata.get("metrics", {})
    feature_importances = ml_metadata.get("feature_importances", {})

    ml_summary = {
        "model_type": ml_metadata.get("model_type", "RandomForestClassifier"),
        "dataset_rows": ml_metadata.get("dataset_rows", 0),
        "crop_count": len(ml_metadata.get("classes", [])),
        "feature_count": len(ml_metadata.get("feature_order", [])),
        "test_accuracy_pct": round(metrics.get("test_accuracy", 0.0) * 100, 2),
        "cv_accuracy_pct": round(metrics.get("cv_5fold_accuracy_mean", 0.0) * 100, 2),
        "f1_macro_pct": round(metrics.get("test_f1_macro", 0.0) * 100, 2),
        "importances": [
            {
                "name": _format_feature_label(feat),
                "raw_key": feat,
                "pct": round(score * 100, 1),
            }
            for feat, score in feature_importances.items()
        ],
    }
    return render_template("main/landing.html", ml_summary=ml_summary)


@main_bp.route("/health")
def health():
    """Lightweight health check endpoint for automated verification."""
    ml_metadata = current_app.config.get("ML_METADATA", {})
    backend = str(current_app.config.get("STORAGE_BACKEND", "json")).lower()
    db_ok = True
    db_status = "json_local_store"
    if backend == "mysql":
        db_ok, db_status = check_mysql_connection(MySQLConfig.from_mapping(current_app.config))

    return jsonify(
        {
            "status": "ok" if db_ok else "degraded",
            "storage_backend": backend,
            "database_connected": db_ok,
            "database_status": db_status,
            "ml_metadata_loaded": bool(ml_metadata),
            "ml_model_loaded": current_app.extensions.get("ml_service") is not None,
            "crop_catalog_loaded": current_app.extensions.get("crop_knowledge") is not None,
            "crop_classes": len(ml_metadata.get("classes", [])),
        }
    )


def _format_feature_label(raw_key: str) -> str:
    """Convert raw dataset column names into readable agricultural labels."""
    labels = {
        "N": "Nitrogen (N)",
        "P": "Phosphorus (P)",
        "K": "Potassium (K)",
        "temperature": "Temperature (°C)",
        "humidity": "Relative Humidity (%)",
        "ph": "Soil pH",
        "rainfall": "Rainfall (mm)",
    }
    return labels.get(raw_key, raw_key)
