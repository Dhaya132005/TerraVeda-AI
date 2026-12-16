"""Dataset exploration script for the Crop Recommendation dataset."""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "Crop_recommendation.csv"
EXPECTED_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"]


def inspect_dataset(dataset_path: Path = DEFAULT_DATASET_PATH) -> dict:
    """Load and inspect the raw CSV dataset and return a structured summary."""
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found at: {dataset_path}")

    df = pd.read_csv(dataset_path)

    missing_columns = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    extra_columns = [col for col in df.columns if col not in EXPECTED_COLUMNS]

    summary = {
        "path": str(dataset_path),
        "shape": df.shape,
        "columns": list(df.columns),
        "missing_expected_columns": missing_columns,
        "extra_columns": extra_columns,
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": {col: int(cnt) for col, cnt in df.isnull().sum().items()},
        "total_missing_values": int(df.isnull().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "unique_crops_count": int(df["label"].nunique()) if "label" in df.columns else 0,
        "label_distribution": (
            {str(k): int(v) for k, v in df["label"].value_counts().sort_index().items()}
            if "label" in df.columns
            else {}
        ),
        "numeric_summary": df.describe().round(4).to_dict(),
    }
    return summary


def print_report(summary: dict) -> None:
    """Print a readable dataset inspection report to stdout."""
    rows, cols = summary["shape"]
    print("=== DATASET INSPECTION REPORT ===")
    print(f"File Path       : {summary['path']}")
    print(f"Shape           : {rows} rows x {cols} columns")
    print(f"Column Names    : {summary['columns']}")
    print(f"Missing Expected: {summary['missing_expected_columns']}")
    print(f"Extra Columns   : {summary['extra_columns']}")
    print("\nData Types:")
    for col, dtype in summary["dtypes"].items():
        print(f"  - {col:<12}: {dtype}")

    print("\nMissing Values:")
    for col, cnt in summary["missing_values"].items():
        print(f"  - {col:<12}: {cnt}")
    print(f"Total Missing   : {summary['total_missing_values']}")
    print(f"Duplicate Rows  : {summary['duplicate_rows']}")

    print(f"\nUnique Crop Labels ({summary['unique_crops_count']}):")
    for crop, count in summary["label_distribution"].items():
        print(f"  - {crop:<14}: {count}")

    print("\nNumeric Feature Ranges (min / mean / max):")
    for col in ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]:
        stats = summary["numeric_summary"].get(col, {})
        print(
            f"  - {col:<12}: min={stats.get('min')}, mean={stats.get('mean')}, max={stats.get('max')}"
        )


if __name__ == "__main__":
    report = inspect_dataset()
    print_report(report)
