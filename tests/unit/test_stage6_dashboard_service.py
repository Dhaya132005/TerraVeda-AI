"""Unit tests for Stage 6 DashboardService analytics and history filtering."""

from pathlib import Path

from app.services.crop_knowledge_service import CropKnowledgeService
from app.services.dashboard_service import DashboardService

PROFILES_PATH = Path(__file__).resolve().parents[2] / "ml" / "artifacts" / "crop_profiles.json"


def _sample_predictions():
    return [
        {
            "id": "p3",
            "farmer_id": "f1",
            "recommended_crop": "apple",
            "probability": 0.99,
            "confidence_pct": 99.0,
            "inputs": {"N": 20.0, "P": 130.0, "K": 200.0, "ph": 5.8, "temperature": 22.0, "humidity": 91.0, "rainfall": 110.0},
            "created_at": "2026-12-15T12:00:00+00:00",
        },
        {
            "id": "p2",
            "farmer_id": "f1",
            "recommended_crop": "rice",
            "probability": 0.94,
            "confidence_pct": 94.0,
            "inputs": {"N": 90.0, "P": 42.0, "K": 43.0, "ph": 6.6, "temperature": 22.5, "humidity": 82.0, "rainfall": 210.0},
            "created_at": "2026-12-14T10:00:00+00:00",
        },
        {
            "id": "p1",
            "farmer_id": "f1",
            "recommended_crop": "rice",
            "probability": 0.97,
            "confidence_pct": 97.0,
            "inputs": {"N": 85.0, "P": 40.0, "K": 40.0, "ph": 6.2, "temperature": 23.0, "humidity": 81.0, "rainfall": 205.0},
            "created_at": "2026-12-13T08:00:00+00:00",
        },
    ]


def test_dashboard_summary_empty_and_populated():
    knowledge = CropKnowledgeService(PROFILES_PATH)
    service = DashboardService(knowledge)

    empty = service.build_dashboard_summary([])
    assert empty["total_predictions"] == 0
    assert empty["top_crop"] is None
    assert empty["avg_ph"] is None

    summary = service.build_dashboard_summary(_sample_predictions())
    assert summary["total_predictions"] == 3
    assert summary["unique_crops_count"] == 2
    assert summary["top_crop"]["key"] == "rice"
    assert summary["top_crop"]["count"] == 2
    assert summary["avg_ph"] == 6.2
    assert summary["avg_confidence_pct"] == 96.7
    assert summary["chart_payload"]["distribution"]["labels"] == ["Rice", "Apple"]
    assert summary["chart_payload"]["distribution"]["counts"] == [2, 1]
    # Trend is chronological oldest -> newest
    assert summary["chart_payload"]["trend"]["N"] == [85.0, 90.0, 20.0]


def test_history_search_filter_and_sort():
    knowledge = CropKnowledgeService(PROFILES_PATH)
    service = DashboardService(knowledge)
    preds = _sample_predictions()

    by_crop = service.filter_prediction_history(preds, crop_filter="rice")
    assert by_crop["total_count"] == 3
    assert by_crop["filtered_count"] == 2
    assert all(item["recommended_crop"] == "rice" for item in by_crop["items"])

    by_botanical = service.filter_prediction_history(preds, query="Malus")
    assert by_botanical["filtered_count"] == 1
    assert by_botanical["items"][0]["recommended_crop"] == "apple"

    oldest_first = service.filter_prediction_history(preds, sort_by="oldest")
    assert [i["id"] for i in oldest_first["items"]] == ["p1", "p2", "p3"]

    by_conf = service.filter_prediction_history(preds, sort_by="highest_confidence")
    assert [i["id"] for i in by_conf["items"]] == ["p3", "p1", "p2"]
