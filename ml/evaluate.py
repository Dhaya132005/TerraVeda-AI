"""Evaluation script for inspecting trained model performance on the holdout test split."""

import json
from pathlib import Path

import joblib
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from ml.train import (
    ARTIFACTS_DIR,
    DATASET_PATH,
    FEATURE_COLUMNS,
    RANDOM_STATE,
    TARGET_COLUMN,
    TEST_SIZE,
    load_and_validate_dataset,
)


def evaluate_saved_model(
    dataset_path: Path = DATASET_PATH,
    artifacts_dir: Path = ARTIFACTS_DIR,
) -> dict:
    """Load the saved model artifact and evaluate it on the stratified holdout test set."""
    model_path = artifacts_dir / "crop_rf_model.joblib"
    metadata_path = artifacts_dir / "crop_metadata.json"

    if not model_path.exists():
        raise FileNotFoundError(f"Trained model not found at: {model_path}")

    df = load_and_validate_dataset(dataset_path)
    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    _, X_test, _, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )

    model = joblib.load(model_path)
    y_pred = model.predict(X_test)

    report_text = classification_report(y_test, y_pred, digits=4)
    cm = confusion_matrix(y_test, y_pred, labels=model.classes_)

    misclassified = []
    for idx, label in enumerate(model.classes_):
        row_total = int(cm[idx].sum())
        correct = int(cm[idx, idx])
        if correct < row_total:
            for col_idx, pred_count in enumerate(cm[idx]):
                if col_idx != idx and pred_count > 0:
                    misclassified.append(
                        {
                            "actual": str(label),
                            "predicted": str(model.classes_[col_idx]),
                            "count": int(pred_count),
                        }
                    )

    metadata = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
    return {
        "classification_report": report_text,
        "misclassified": misclassified,
        "test_samples": int(len(y_test)),
        "metadata_metrics": metadata.get("metrics", {}),
    }


if __name__ == "__main__":
    eval_results = evaluate_saved_model()
    print("=== HOLDOUT TEST CLASSIFICATION REPORT ===")
    print(eval_results["classification_report"])
    print(f"Total Holdout Samples: {eval_results['test_samples']}")
    print(f"Misclassifications   : {eval_results['misclassified'] or 'None'}")
