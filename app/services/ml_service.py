"""Machine Learning inference service backed by the trained Random Forest model."""

import json
from pathlib import Path

import joblib
import pandas as pd

from app.utils.validators import CROP_PARAMETER_SPECS, validate_crop_parameters


class CropMLService:
    """Loads trained Random Forest artifacts once and serves crop predictions."""

    def __init__(self, model_path: Path, metadata_path: Path) -> None:
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path)

        if not self.model_path.exists():
            raise FileNotFoundError(f"Trained ML model artifact not found: {self.model_path}")
        if not self.metadata_path.exists():
            raise FileNotFoundError(f"ML metadata artifact not found: {self.metadata_path}")

        self.model = joblib.load(self.model_path)
        self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        self.feature_order: list[str] = self.metadata["feature_order"]
        self.feature_bounds: dict = self.metadata.get("feature_bounds", {})
        self.classes: list[str] = [str(c) for c in self.model.classes_]

    def predict(self, raw_inputs: dict, top_k: int = 3) -> dict:
        """Validate seven field parameters and return crop prediction with real probabilities."""
        validated, errors = validate_crop_parameters(raw_inputs)
        if errors or validated is None:
            raise ValueError(f"Invalid crop parameters: {errors}")

        ordered_row = [[validated[col] for col in self.feature_order]]
        features_df = pd.DataFrame(ordered_row, columns=self.feature_order)

        probabilities = self.model.predict_proba(features_df)[0]
        ranked = sorted(
            zip(self.classes, probabilities),
            key=lambda item: float(item[1]),
            reverse=True,
        )

        top_crop, top_prob = ranked[0]
        alternatives = [
            {
                "crop": crop_name,
                "probability": round(float(prob), 4),
                "confidence_pct": round(float(prob) * 100, 2),
            }
            for crop_name, prob in ranked[: max(1, top_k)]
            if float(prob) > 0.0
        ]

        return {
            "recommended_crop": str(top_crop),
            "probability": round(float(top_prob), 4),
            "confidence_pct": round(float(top_prob) * 100, 2),
            "alternatives": alternatives,
            "inputs": validated,
            "distribution_notes": self._check_dataset_bounds(validated),
            "model_metrics": self.metadata.get("metrics", {}),
        }

    def _check_dataset_bounds(self, validated: dict[str, float]) -> list[str]:
        """Flag inputs outside the observed training dataset min-max range for transparency."""
        notes: list[str] = []
        for feature in self.feature_order:
            bounds = self.feature_bounds.get(feature)
            if not bounds:
                continue
            val = validated[feature]
            min_obs = bounds["min"]
            max_obs = bounds["max"]
            if val < min_obs or val > max_obs:
                spec = CROP_PARAMETER_SPECS[feature]
                notes.append(
                    f"{spec['label']} ({val:g} {spec['unit']}) lies outside the training dataset's "
                    f"observed range ({min_obs:g}–{max_obs:g} {spec['unit']}); treat prediction as extrapolated."
                )
        return notes
