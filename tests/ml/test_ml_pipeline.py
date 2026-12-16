"""Unit tests for Stage 1 Machine Learning pipeline and saved artifacts."""

import json
from pathlib import Path

import joblib
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "Crop_recommendation.csv"
EXPECTED_FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def test_artifacts_exist():
    assert (ARTIFACTS_DIR / "crop_rf_model.joblib").exists()
    assert (ARTIFACTS_DIR / "crop_metadata.json").exists()
    assert (ARTIFACTS_DIR / "crop_profiles.json").exists()


def test_metadata_schema_and_classes():
    metadata = json.loads((ARTIFACTS_DIR / "crop_metadata.json").read_text(encoding="utf-8"))
    assert metadata["feature_order"] == EXPECTED_FEATURES
    assert len(metadata["classes"]) == 22
    assert metadata["dataset_rows"] == 2200
    assert 0.0 <= metadata["metrics"]["test_accuracy"] <= 1.0


def test_crop_profiles_cover_all_classes():
    metadata = json.loads((ARTIFACTS_DIR / "crop_metadata.json").read_text(encoding="utf-8"))
    profiles = json.loads((ARTIFACTS_DIR / "crop_profiles.json").read_text(encoding="utf-8"))
    assert set(profiles.keys()) == set(metadata["classes"])
    for crop_data in profiles.values():
        assert crop_data["sample_count"] == 100
        assert set(crop_data["features"].keys()) == set(EXPECTED_FEATURES)


def test_model_prediction_and_probabilities():
    model = joblib.load(ARTIFACTS_DIR / "crop_rf_model.joblib")
    sample = pd.DataFrame(
        [[90, 42, 43, 20.88, 82.00, 6.50, 202.94]],
        columns=EXPECTED_FEATURES,
    )
    pred = model.predict(sample)[0]
    probs = model.predict_proba(sample)[0]

    assert pred in model.classes_
    assert len(probs) == len(model.classes_)
    assert abs(float(probs.sum()) - 1.0) < 1e-6


def test_dataset_matches_expected_schema():
    df = pd.read_csv(DATASET_PATH)
    assert list(df.columns) == EXPECTED_FEATURES + ["label"]
    assert df.isnull().sum().sum() == 0
    assert df.duplicated().sum() == 0
