"""Analytics, dashboard summary, and prediction history filtering service."""

from collections import Counter
from datetime import datetime

from app.services.crop_knowledge_service import CropKnowledgeService


def format_prediction_date(iso_str: str) -> str:
    """Format ISO-8601 UTC timestamp into a clean human-readable date string."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%b %d, %Y · %H:%M")
    except ValueError:
        return iso_str


def format_short_date(iso_str: str) -> str:
    """Short date label used on chart axes."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%b %d")
    except ValueError:
        return iso_str[:10]


class DashboardService:
    """Transforms saved prediction records into dashboard KPIs, charts, and filtered history."""

    def __init__(self, crop_knowledge: CropKnowledgeService) -> None:
        self.crop_knowledge = crop_knowledge

    def _enrich_record(self, record: dict) -> dict:
        details = self.crop_knowledge.get_crop_details(record["recommended_crop"])
        return {
            **record,
            "display_name": details["display_name"],
            "botanical_name": details["botanical_name"],
            "category": details["category"],
            "image_path": details["image_path"],
            "formatted_date": format_prediction_date(record.get("created_at", "")),
            "short_date": format_short_date(record.get("created_at", "")),
        }

    def build_dashboard_summary(self, predictions: list[dict]) -> dict:
        """Compute farmer-specific prediction KPIs, charts, and recent activity."""
        total = len(predictions)
        if total == 0:
            return {
                "total_predictions": 0,
                "unique_crops_count": 0,
                "top_crop": None,
                "avg_confidence_pct": None,
                "avg_ph": None,
                "avg_npk": None,
                "recent_predictions": [],
                "chart_payload": {
                    "distribution": {"labels": [], "counts": []},
                    "trend": {"labels": [], "N": [], "P": [], "K": []},
                },
            }

        enriched = [self._enrich_record(item) for item in predictions]
        crop_counts = Counter(item["recommended_crop"] for item in enriched)
        top_crop_key, top_crop_count = crop_counts.most_common(1)[0]
        top_crop_details = self.crop_knowledge.get_crop_details(top_crop_key)

        avg_conf = round(sum(float(item["confidence_pct"]) for item in enriched) / total, 1)
        avg_ph = round(sum(float(item["inputs"]["ph"]) for item in enriched) / total, 2)
        avg_n = round(sum(float(item["inputs"]["N"]) for item in enriched) / total, 1)
        avg_p = round(sum(float(item["inputs"]["P"]) for item in enriched) / total, 1)
        avg_k = round(sum(float(item["inputs"]["K"]) for item in enriched) / total, 1)

        distribution_labels = []
        distribution_counts = []
        for crop_key, count in crop_counts.most_common(6):
            details = self.crop_knowledge.get_crop_details(crop_key)
            distribution_labels.append(details["display_name"])
            distribution_counts.append(count)

        # Up to last 8 predictions ordered oldest -> newest for trend line
        trend_slice = list(reversed(enriched[:8]))
        trend_labels = [
            f"{item['short_date']} ({item['display_name']})" for item in trend_slice
        ]

        return {
            "total_predictions": total,
            "unique_crops_count": len(crop_counts),
            "top_crop": {
                "key": top_crop_key,
                "display_name": top_crop_details["display_name"],
                "count": top_crop_count,
            },
            "avg_confidence_pct": avg_conf,
            "avg_ph": avg_ph,
            "avg_npk": {"N": avg_n, "P": avg_p, "K": avg_k},
            "recent_predictions": enriched[:5],
            "chart_payload": {
                "distribution": {
                    "labels": distribution_labels,
                    "counts": distribution_counts,
                },
                "trend": {
                    "labels": trend_labels,
                    "N": [round(float(item["inputs"]["N"]), 1) for item in trend_slice],
                    "P": [round(float(item["inputs"]["P"]), 1) for item in trend_slice],
                    "K": [round(float(item["inputs"]["K"]), 1) for item in trend_slice],
                },
            },
        }

    def filter_prediction_history(
        self,
        predictions: list[dict],
        query: str = "",
        crop_filter: str = "",
        sort_by: str = "newest",
    ) -> dict:
        """Search, filter, and sort a farmer's prediction history cleanly."""
        enriched = [self._enrich_record(item) for item in predictions]

        crop_counter = Counter(item["recommended_crop"] for item in enriched)
        available_crops = []
        for crop_key, count in sorted(crop_counter.items()):
            details = self.crop_knowledge.get_crop_details(crop_key)
            available_crops.append(
                {
                    "key": crop_key,
                    "display_name": details["display_name"],
                    "count": count,
                }
            )

        clean_crop = (crop_filter or "").strip().lower()
        clean_query = (query or "").strip().lower()

        filtered = enriched
        if clean_crop and clean_crop != "all":
            filtered = [item for item in filtered if item["recommended_crop"] == clean_crop]

        if clean_query:
            filtered = [
                item
                for item in filtered
                if clean_query in item["recommended_crop"].lower()
                or clean_query in item["display_name"].lower()
                or clean_query in item["botanical_name"].lower()
                or clean_query in item["category"].lower()
                or clean_query in item["formatted_date"].lower()
            ]

        if sort_by == "oldest":
            filtered.sort(key=lambda item: item.get("created_at", ""))
        elif sort_by == "highest_confidence":
            filtered.sort(
                key=lambda item: (float(item.get("confidence_pct", 0.0)), item.get("created_at", "")),
                reverse=True,
            )
        else:
            filtered.sort(key=lambda item: item.get("created_at", ""), reverse=True)

        return {
            "items": filtered,
            "total_count": len(enriched),
            "filtered_count": len(filtered),
            "available_crops": available_crops,
        }
