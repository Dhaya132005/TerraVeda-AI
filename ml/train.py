"""Offline training pipeline for the Smart Crop Recommendation Random Forest model."""

from datetime import datetime, timezone
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "Crop_recommendation.csv"
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TARGET_COLUMN = "label"
RANDOM_STATE = 42
TEST_SIZE = 0.2


def load_and_validate_dataset(dataset_path: Path = DATASET_PATH) -> pd.DataFrame:
    """Load the genuine dataset and verify schema and cleanliness."""
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset file not found at: {dataset_path}")

    df = pd.read_csv(dataset_path)
    required = FEATURE_COLUMNS + [TARGET_COLUMN]
    missing_cols = [col for col in required if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing required columns: {missing_cols}")

    if df[required].isnull().any().any():
        raise ValueError("Dataset contains missing values; clean data before training.")

    return df


def build_crop_profiles(df: pd.DataFrame) -> dict:
    """Compute genuine per-crop feature statistics directly from the dataset."""
    profiles = {}
    for crop_name, group in df.groupby(TARGET_COLUMN):
        crop_stats = {}
        for feature in FEATURE_COLUMNS:
            series = group[feature]
            crop_stats[feature] = {
                "min": round(float(series.min()), 2),
                "q25": round(float(series.quantile(0.25)), 2),
                "mean": round(float(series.mean()), 2),
                "q75": round(float(series.quantile(0.75)), 2),
                "max": round(float(series.max()), 2),
            }
        profiles[str(crop_name)] = {
            "sample_count": int(len(group)),
            "features": crop_stats,
        }
    return dict(sorted(profiles.items()))


def train_model(dataset_path: Path = DATASET_PATH, artifacts_dir: Path = ARTIFACTS_DIR) -> dict:
    """Train RandomForestClassifier, evaluate on stratified holdout & CV, and save artifacts."""
    df = load_and_validate_dataset(dataset_path)
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )

    # 5-fold stratified cross-validation strictly on the training split
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    cv_scores = cross_val_score(model, X_train, y_train, cv=cv, scoring="accuracy")

    # Fit final model on full training split and evaluate on untouched test split
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    test_accuracy = float(accuracy_score(y_test, y_pred))
    test_precision_macro = float(precision_score(y_test, y_pred, average="macro"))
    test_recall_macro = float(recall_score(y_test, y_pred, average="macro"))
    test_f1_macro = float(f1_score(y_test, y_pred, average="macro"))

    feature_importances = {
        feature: round(float(score), 4)
        for feature, score in zip(FEATURE_COLUMNS, model.feature_importances_)
    }

    feature_bounds = {
        feature: {
            "min": round(float(df[feature].min()), 4),
            "max": round(float(df[feature].max()), 4),
            "mean": round(float(df[feature].mean()), 4),
        }
        for feature in FEATURE_COLUMNS
    }

    metadata = {
        "model_type": "RandomForestClassifier",
        "scikit_learn_params": {
            "n_estimators": 100,
            "random_state": RANDOM_STATE,
        },
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "feature_order": FEATURE_COLUMNS,
        "classes": [str(c) for c in model.classes_],
        "feature_bounds": feature_bounds,
        "feature_importances": dict(
            sorted(feature_importances.items(), key=lambda item: item[1], reverse=True)
        ),
        "metrics": {
            "cv_5fold_accuracy_mean": round(float(np.mean(cv_scores)), 4),
            "cv_5fold_accuracy_std": round(float(np.std(cv_scores)), 4),
            "test_accuracy": round(test_accuracy, 4),
            "test_precision_macro": round(test_precision_macro, 4),
            "test_recall_macro": round(test_recall_macro, 4),
            "test_f1_macro": round(test_f1_macro, 4),
        },
    }

    crop_profiles = build_crop_profiles(df)

    model_path = artifacts_dir / "crop_rf_model.joblib"
    metadata_path = artifacts_dir / "crop_metadata.json"
    profiles_path = artifacts_dir / "crop_profiles.json"

    joblib.dump(model, model_path)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    profiles_path.write_text(json.dumps(crop_profiles, indent=2), encoding="utf-8")

    return metadata


if __name__ == "__main__":
    results = train_model()
    print("=== MODEL TRAINING COMPLETE ===")
    print(f"Model Type      : {results['model_type']}")
    print(f"Train / Test    : {results['train_rows']} / {results['test_rows']} rows")
    print(f"Classes         : {len(results['classes'])}")
    print("Metrics (Measured on Genuine Dataset):")
    for metric_name, metric_val in results["metrics"].items():
        print(f"  - {metric_name:<25}: {metric_val}")
    print("Feature Importances:")
    for feat, imp in results["feature_importances"].items():
        print(f"  - {feat:<12}: {imp}")
