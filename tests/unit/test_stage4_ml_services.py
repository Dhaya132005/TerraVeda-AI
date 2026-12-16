"""Unit tests for Stage 4 soil validation, ML inference service, and crop knowledge."""

import json
from pathlib import Path
import pytest

from app.services.crop_knowledge_service import CROP_CATALOG, CropKnowledgeService
from app.services.ml_service import CropMLService
from app.utils.validators import validate_crop_parameters

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
STATIC_DIR = PROJECT_ROOT / "app" / "static"


def test_validate_crop_parameters_valid_and_edge_cases():
    valid_inputs = {
        "N": "90",
        "P": "42",
        "K": "43",
        "temperature": "20.88",
        "humidity": "82.0",
        "ph": "6.5",
        "rainfall": "202.94",
    }
    cleaned, errors = validate_crop_parameters(valid_inputs)
    assert errors == {}
    assert cleaned == {
        "N": 90.0,
        "P": 42.0,
        "K": 43.0,
        "ph": 6.5,
        "temperature": 20.88,
        "humidity": 82.0,
        "rainfall": 202.94,
    }

    bad_inputs = {
        "N": "-10",
        "P": "abc",
        "K": "",
        "temperature": "nan",
        "humidity": "120",
        "ph": "15.2",
        "rainfall": True,
    }
    cleaned_bad, bad_errors = validate_crop_parameters(bad_inputs)
    assert cleaned_bad is None
    assert set(bad_errors.keys()) == {"N", "P", "K", "temperature", "humidity", "ph", "rainfall"}


def test_ml_service_predicts_genuine_sample_and_flags_extrapolation():
    service = CropMLService(
        ARTIFACTS_DIR / "crop_rf_model.joblib",
        ARTIFACTS_DIR / "crop_metadata.json",
    )

    rice_sample = {
        "N": 90,
        "P": 42,
        "K": 43,
        "temperature": 20.88,
        "humidity": 82.0,
        "ph": 6.50,
        "rainfall": 202.94,
    }
    result = service.predict(rice_sample, top_k=3)
    assert result["recommended_crop"] == "rice"
    assert 0.0 < result["probability"] <= 1.0
    assert result["confidence_pct"] == round(result["probability"] * 100, 2)
    assert len(result["alternatives"]) >= 1
    assert result["alternatives"][0]["crop"] == "rice"
    assert result["distribution_notes"] == []

    # Input above observed N max (140) but inside physical validator bound (250)
    extrapolated_sample = {**rice_sample, "N": 200}
    extrapolated_res = service.predict(extrapolated_sample)
    assert len(extrapolated_res["distribution_notes"]) == 1
    assert "Nitrogen" in extrapolated_res["distribution_notes"][0]

    with pytest.raises(ValueError):
        service.predict({"N": "invalid"})


def test_crop_catalog_covers_all_22_classes_with_existing_images():
    metadata = json.loads((ARTIFACTS_DIR / "crop_metadata.json").read_text(encoding="utf-8"))
    knowledge = CropKnowledgeService(ARTIFACTS_DIR / "crop_profiles.json")

    assert set(metadata["classes"]).issubset(set(CROP_CATALOG.keys()))
    for crop_key in metadata["classes"]:
        details = knowledge.get_crop_details(crop_key)
        assert details["display_name"]
        assert details["botanical_name"]
        assert details["sample_count"] == 100
        assert (STATIC_DIR / details["image_path"]).exists(), f"Missing image: {details['image_path']}"


def test_agricultural_suggestion_engine_low_high_and_optimal():
    knowledge = CropKnowledgeService(ARTIFACTS_DIR / "crop_profiles.json")

    # Apple profile has high P (q25~126.75), high K (q25~197), low N (mean~20.8)
    inputs = {
        "N": 20.0,         # optimal for apple
        "P": 25.0,         # low for apple
        "K": 200.0,        # optimal for apple
        "ph": 8.5,         # high for apple
        "rainfall": 112.0, # optimal for apple
        "humidity": 92.0,  # optimal for apple
        "temperature": 22.5,  # optimal for apple
    }
    advice = knowledge.generate_suggestions("apple", inputs)
    assert advice["total_parameters"] == 7
    assert advice["optimal_count"] == 5

    by_param = {item["parameter"]: item for item in advice["suggestions"]}
    assert by_param["P"]["status"] == "low"
    assert by_param["ph"]["status"] == "high"
    assert by_param["N"]["status"] == "optimal"
    # Actionable low/high suggestions come before optimal confirmations
    assert advice["suggestions"][0]["status"] in ("low", "high")
