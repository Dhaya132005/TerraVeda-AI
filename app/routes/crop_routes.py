"""Crop dashboard, prediction form, result report, and prediction history routes."""

from datetime import datetime
from flask import Blueprint, abort, current_app, g, redirect, render_template, request, url_for

from app.services.dashboard_service import DashboardService
from app.utils.decorators import login_required
from app.utils.validators import CROP_PARAMETER_SPECS, validate_crop_parameters

crop_bp = Blueprint("crop", __name__)

SAMPLE_PRESETS = [
    {
        "label": "Monsoon Paddy Soil",
        "subtitle": "High rainfall · Neutral loam",
        "params": {
            "N": 90,
            "P": 42,
            "K": 43,
            "ph": 6.5,
            "temperature": 22.5,
            "humidity": 82.0,
            "rainfall": 210.0,
        },
    },
    {
        "label": "Cool Highland Orchard",
        "subtitle": "High P & K · High humidity",
        "params": {
            "N": 22,
            "P": 132,
            "K": 200,
            "ph": 5.9,
            "temperature": 22.6,
            "humidity": 92.0,
            "rainfall": 112.0,
        },
    },
    {
        "label": "Dryland Pulse Plot",
        "subtitle": "Low rainfall · Balanced N-P-K",
        "params": {
            "N": 40,
            "P": 68,
            "K": 78,
            "ph": 7.2,
            "temperature": 19.0,
            "humidity": 17.5,
            "rainfall": 78.0,
        },
    },
]


def _format_timestamp(iso_str: str) -> str:
    """Format ISO-8601 UTC string into a clean human-readable timestamp."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%b %d, %Y · %H:%M UTC")
    except ValueError:
        return iso_str


def _build_chart_payload(comparison: list[dict], alternatives: list[dict], crop_details: dict) -> dict:
    """Prepare normalized comparison values and probability bars for Chart.js."""
    radar_labels = []
    user_normalized = []
    ideal_normalized = []
    raw_details = []

    for row in comparison:
        # Normalize relative to [min..max] of the crop's dataset bounds with mild padding
        low = min(row["dataset_min"], row["user_value"])
        high = max(row["dataset_max"], row["user_value"])
        span = (high - low) if (high - low) > 1e-6 else 1.0

        user_pct = round(((row["user_value"] - low) / span) * 100, 1)
        ideal_pct = round(((row["ideal_mean"] - low) / span) * 100, 1)

        radar_labels.append(row["label"].replace("Relative ", ""))
        user_normalized.append(user_pct)
        ideal_normalized.append(ideal_pct)
        raw_details.append(
            {
                "label": row["label"],
                "unit": row["unit"],
                "user": row["user_value"],
                "ideal_mean": row["ideal_mean"],
                "ideal_range": f"{row['ideal_low']:g}–{row['ideal_high']:g}",
            }
        )

    alt_labels = [
        crop_details["display_name"] if idx == 0 else item["crop"].title()
        for idx, item in enumerate(alternatives)
    ]
    alt_scores = [item["confidence_pct"] for item in alternatives]

    return {
        "radar": {
            "labels": radar_labels,
            "user": user_normalized,
            "ideal": ideal_normalized,
            "details": raw_details,
        },
        "probabilities": {
            "labels": alt_labels,
            "scores": alt_scores,
        },
    }


@crop_bp.route("/predict", methods=["GET", "POST"])
@login_required
def predict():
    """Render the 7-parameter crop prediction form and run Random Forest inference."""
    errors: dict[str, str] = {}
    form_data: dict[str, str] = {}

    if request.method == "POST":
        form_data = {key: request.form.get(key, "").strip() for key in CROP_PARAMETER_SPECS}
        cleaned, errors = validate_crop_parameters(form_data)

        if not errors and cleaned is not None:
            ml_service = current_app.extensions.get("ml_service")
            if ml_service is None:
                abort(500)

            prediction = ml_service.predict(cleaned, top_k=4)
            repo = current_app.extensions["repository"]
            saved = repo.save_prediction(
                {
                    "farmer_id": g.user["id"],
                    "recommended_crop": prediction["recommended_crop"],
                    "probability": prediction["probability"],
                    "confidence_pct": prediction["confidence_pct"],
                    "alternatives": prediction["alternatives"],
                    "inputs": prediction["inputs"],
                    "distribution_notes": prediction["distribution_notes"],
                }
            )
            return redirect(url_for("crop.prediction_result", prediction_id=saved["id"]))

    soil_fields = [
        {"key": k, **v} for k, v in CROP_PARAMETER_SPECS.items() if v["group"] == "soil"
    ]
    climate_fields = [
        {"key": k, **v} for k, v in CROP_PARAMETER_SPECS.items() if v["group"] == "climate"
    ]

    return render_template(
        "crop/predict.html",
        soil_fields=soil_fields,
        climate_fields=climate_fields,
        presets=SAMPLE_PRESETS,
        form_data=form_data,
        errors=errors,
    )


@crop_bp.route("/predictions/<prediction_id>", methods=["GET"])
@login_required
def prediction_result(prediction_id: str):
    """Display the recommended crop, genuine confidence, Chart.js visuals, and advice."""
    repo = current_app.extensions["repository"]
    prediction = repo.get_prediction_by_id(prediction_id)

    if not prediction or prediction["farmer_id"] != g.user["id"]:
        abort(404)

    knowledge = current_app.extensions.get("crop_knowledge")
    if knowledge is None:
        abort(500)

    crop_details = knowledge.get_crop_details(prediction["recommended_crop"])
    guidance = knowledge.generate_suggestions(prediction["recommended_crop"], prediction["inputs"])

    alternatives_enriched = []
    for alt in prediction.get("alternatives", []):
        alt_details = knowledge.get_crop_details(alt["crop"])
        alternatives_enriched.append(
            {
                **alt,
                "display_name": alt_details["display_name"],
                "botanical_name": alt_details["botanical_name"],
            }
        )

    chart_payload = _build_chart_payload(
        guidance["comparison"],
        prediction.get("alternatives", []),
        crop_details,
    )

    return render_template(
        "crop/result.html",
        prediction=prediction,
        created_label=_format_timestamp(prediction.get("created_at", "")),
        crop_details=crop_details,
        alternatives=alternatives_enriched,
        guidance=guidance,
        chart_payload=chart_payload,
    )


@crop_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    """Render the personalized farmer dashboard with statistics, charts, and recent activity."""
    repo = current_app.extensions["repository"]
    knowledge = current_app.extensions.get("crop_knowledge")
    if knowledge is None:
        abort(500)

    predictions = repo.list_predictions_by_farmer(g.user["id"])
    summary = DashboardService(knowledge).build_dashboard_summary(predictions)

    return render_template(
        "dashboard/index.html",
        farmer=g.user,
        summary=summary,
    )


@crop_bp.route("/history", methods=["GET"])
@login_required
def history():
    """Render searchable, filterable prediction history for the authenticated farmer."""
    repo = current_app.extensions["repository"]
    knowledge = current_app.extensions.get("crop_knowledge")
    if knowledge is None:
        abort(500)

    query = request.args.get("q", "").strip()
    crop_filter = request.args.get("crop", "all").strip().lower()
    sort_by = request.args.get("sort", "newest").strip().lower()
    if sort_by not in ("newest", "oldest", "highest_confidence"):
        sort_by = "newest"

    predictions = repo.list_predictions_by_farmer(g.user["id"])
    history_data = DashboardService(knowledge).filter_prediction_history(
        predictions=predictions,
        query=query,
        crop_filter=crop_filter,
        sort_by=sort_by,
    )

    return render_template(
        "crop/history.html",
        history=history_data,
        filters={"q": query, "crop": crop_filter, "sort": sort_by},
    )
