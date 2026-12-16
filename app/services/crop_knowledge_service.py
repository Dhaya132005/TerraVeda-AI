"""Crop details catalog and genuine-profile agricultural suggestion engine."""

import json
from pathlib import Path

from app.utils.validators import CROP_PARAMETER_SPECS

CROP_CATALOG = {
    "rice": {
        "display_name": "Rice",
        "botanical_name": "Oryza sativa",
        "category": "Cereal Grain",
        "season": "Kharif / Monsoon",
        "soil_type": "Clayey loam with high water retention",
        "image_filename": "grain-cereal.svg",
        "summary": "A high-moisture staple grain thriving in warm, humid lowlands with steady rainfall or controlled paddy irrigation.",
    },
    "maize": {
        "display_name": "Maize",
        "botanical_name": "Zea mays",
        "category": "Cereal Grain",
        "season": "Kharif & Rabi",
        "soil_type": "Well-drained fertile loamy soil",
        "image_filename": "grain-cereal.svg",
        "summary": "A versatile warm-season cereal requiring balanced nitrogen nutrition and moderate, evenly distributed moisture.",
    },
    "chickpea": {
        "display_name": "Chickpea",
        "botanical_name": "Cicer arietinum",
        "category": "Pulse / Legume",
        "season": "Rabi / Cool Dry",
        "soil_type": "Sandy loam to medium black soil",
        "image_filename": "legume-pulse.svg",
        "summary": "A nitrogen-fixing cool-season legume well suited to low-humidity regions with moderate phosphorus reserves.",
    },
    "kidneybeans": {
        "display_name": "Kidney Beans",
        "botanical_name": "Phaseolus vulgaris",
        "category": "Pulse / Legume",
        "season": "Kharif / Mild Highland",
        "soil_type": "Well-drained loamy soil",
        "image_filename": "legume-pulse.svg",
        "summary": "A temperate pulse crop preferring mild temperatures, slightly acidic soil, and consistent rainfall without waterlogging.",
    },
    "pigeonpeas": {
        "display_name": "Pigeon Peas",
        "botanical_name": "Cajanus cajan",
        "category": "Pulse / Legume",
        "season": "Kharif / Semi-Arid",
        "soil_type": "Deep well-drained loam or black soil",
        "image_filename": "legume-pulse.svg",
        "summary": "A deep-rooted drought-tolerant legume that enriches soil nitrogen while handling warm, variable rainfall conditions.",
    },
    "mothbeans": {
        "display_name": "Moth Beans",
        "botanical_name": "Vigna aconitifolia",
        "category": "Pulse / Legume",
        "season": "Kharif / Arid",
        "soil_type": "Light sandy to loamy dryland soil",
        "image_filename": "legume-pulse.svg",
        "summary": "A heat-resilient arid-zone legume requiring minimal rainfall and thriving in warm, low-moisture soils.",
    },
    "mungbean": {
        "display_name": "Mung Bean",
        "botanical_name": "Vigna radiata",
        "category": "Pulse / Legume",
        "season": "Kharif & Summer",
        "soil_type": "Well-drained sandy loam",
        "image_filename": "legume-pulse.svg",
        "summary": "A short-duration leguminous crop suited to warm, humid weather with moderate soil fertility.",
    },
    "blackgram": {
        "display_name": "Black Gram",
        "botanical_name": "Vigna mungo",
        "category": "Pulse / Legume",
        "season": "Kharif & Summer",
        "soil_type": "Medium-textured loamy or black cotton soil",
        "image_filename": "legume-pulse.svg",
        "summary": "A warm-season pulse valued for soil-nitrogen replenishment under moderate rainfall and neutral-to-slightly-alkaline pH.",
    },
    "lentil": {
        "display_name": "Lentil",
        "botanical_name": "Lens culinaris",
        "category": "Pulse / Legume",
        "season": "Rabi / Cool Season",
        "soil_type": "Light loamy to alluvial soil",
        "image_filename": "legume-pulse.svg",
        "summary": "A cool-weather pulse flourishing with modest rainfall, gentle temperatures, and balanced phosphorus.",
    },
    "pomegranate": {
        "display_name": "Pomegranate",
        "botanical_name": "Punica granatum",
        "category": "Orchard Fruit",
        "season": "Perennial / Semi-Arid",
        "soil_type": "Deep loamy to alluvial well-drained soil",
        "image_filename": "orchard-fruit.svg",
        "summary": "A hardy orchard crop performing best in warm climates with high humidity tolerance and good soil drainage.",
    },
    "banana": {
        "display_name": "Banana",
        "botanical_name": "Musa acuminata",
        "category": "Tropical Fruit",
        "season": "Year-round Tropical",
        "soil_type": "Deep, humus-rich loamy soil",
        "image_filename": "orchard-fruit.svg",
        "summary": "A potassium-loving tropical fruit crop requiring rich nitrogen-phosphorus nutrition, warm weather, and high humidity.",
    },
    "mango": {
        "display_name": "Mango",
        "botanical_name": "Mangifera indica",
        "category": "Orchard Fruit",
        "season": "Perennial / Summer Harvest",
        "soil_type": "Deep alluvial or lateritic loam",
        "image_filename": "orchard-fruit.svg",
        "summary": "A warm-climate orchard tree thriving in moderate humidity, low-to-moderate rainfall, and slightly acidic-to-neutral soils.",
    },
    "grapes": {
        "display_name": "Grapes",
        "botanical_name": "Vitis vinifera",
        "category": "Orchard Fruit",
        "season": "Perennial / Temperate-Warm",
        "soil_type": "Well-drained sandy loam",
        "image_filename": "orchard-fruit.svg",
        "summary": "A high-potassium, high-phosphorus vine crop thriving in moderate temperatures and crisp, well-drained soils.",
    },
    "watermelon": {
        "display_name": "Watermelon",
        "botanical_name": "Citrullus lanatus",
        "category": "Cucurbit Fruit",
        "season": "Summer / Zaid",
        "soil_type": "Sandy loam with rapid drainage",
        "image_filename": "orchard-fruit.svg",
        "summary": "A warm-weather vine crop favoring high nitrogen, low rainfall, and bright, warm growing conditions.",
    },
    "muskmelon": {
        "display_name": "Muskmelon",
        "botanical_name": "Cucumis melo",
        "category": "Cucurbit Fruit",
        "season": "Summer / Zaid",
        "soil_type": "Sandy to sandy-loam riverbeds",
        "image_filename": "orchard-fruit.svg",
        "summary": "A fast-maturing summer melon flourishing in warm, humid air with minimal rainfall and nitrogen-rich soil.",
    },
    "apple": {
        "display_name": "Apple",
        "botanical_name": "Malus domestica",
        "category": "Temperate Fruit",
        "season": "Temperate Perennial",
        "soil_type": "Deep, fertile, slightly acidic loam",
        "image_filename": "orchard-fruit.svg",
        "summary": "A cool-temperate orchard crop characterized by very high potassium and phosphorus demand with high ambient humidity.",
    },
    "orange": {
        "display_name": "Orange",
        "botanical_name": "Citrus × sinensis",
        "category": "Citrus Fruit",
        "season": "Perennial / Subtropical",
        "soil_type": "Well-drained sandy loam",
        "image_filename": "orchard-fruit.svg",
        "summary": "A subtropical citrus crop thriving in humid conditions with moderate rainfall and low-to-moderate nitrogen inputs.",
    },
    "papaya": {
        "display_name": "Papaya",
        "botanical_name": "Carica papaya",
        "category": "Tropical Fruit",
        "season": "Year-round Tropical",
        "soil_type": "Rich, well-drained sandy loam",
        "image_filename": "orchard-fruit.svg",
        "summary": "A fast-growing tropical fruit requiring high warmth, high humidity, and generous moisture without standing water.",
    },
    "coconut": {
        "display_name": "Coconut",
        "botanical_name": "Cocos nucifera",
        "category": "Plantation Crop",
        "season": "Perennial Coastal",
        "soil_type": "Coastal sandy loam or alluvial soil",
        "image_filename": "plantation-tropical.svg",
        "summary": "A humid-tropical coastal palm thriving under heavy seasonal rainfall, high humidity, and steady warmth.",
    },
    "cotton": {
        "display_name": "Cotton",
        "botanical_name": "Gossypium hirsutum",
        "category": "Fiber Crop",
        "season": "Kharif / Warm Season",
        "soil_type": "Deep black cotton soil or fertile loam",
        "image_filename": "fiber-field.svg",
        "summary": "A warm-climate fiber crop requiring substantial nitrogen and moderate rainfall during vegetative and boll stages.",
    },
    "jute": {
        "display_name": "Jute",
        "botanical_name": "Corchorus olitorius",
        "category": "Fiber Crop",
        "season": "Kharif / Humid Monsoon",
        "soil_type": "Alluvial river-basin loam",
        "image_filename": "fiber-field.svg",
        "summary": "A monsoon bast-fiber crop flourishing in warm, very humid river plains with abundant seasonal rainfall.",
    },
    "coffee": {
        "display_name": "Coffee",
        "botanical_name": "Coffea arabica",
        "category": "Plantation Crop",
        "season": "Perennial Shade-Grown",
        "soil_type": "Humus-rich slightly acidic forest loam",
        "image_filename": "plantation-tropical.svg",
        "summary": "An upland plantation crop needing nitrogen-rich soil, generous rainfall, and mild tropical temperatures.",
    },
}


class CropKnowledgeService:
    """Provides crop encyclopedia metadata and dataset-grounded agricultural suggestions."""

    def __init__(self, profiles_path: Path) -> None:
        self.profiles_path = Path(profiles_path)
        if not self.profiles_path.exists():
            raise FileNotFoundError(f"Crop profiles artifact not found: {self.profiles_path}")
        self.profiles: dict = json.loads(self.profiles_path.read_text(encoding="utf-8"))

    def get_crop_details(self, crop_key: str) -> dict:
        """Return botanical details, SVG specimen path, and genuine dataset feature stats."""
        normalized = crop_key.strip().lower()
        catalog_entry = CROP_CATALOG.get(
            normalized,
            {
                "display_name": normalized.title(),
                "botanical_name": "Agricultural Cultivar",
                "category": "Recommended Crop",
                "season": "Regional Growing Season",
                "soil_type": "Well-prepared agricultural loam",
                "image_filename": "grain-cereal.svg",
                "summary": "Recommended by the Random Forest model based on your field parameters.",
            },
        )
        profile = self.profiles.get(normalized, {})
        return {
            "crop_key": normalized,
            **catalog_entry,
            "image_path": f"images/crops/{catalog_entry['image_filename']}",
            "sample_count": profile.get("sample_count", 0),
            "feature_stats": profile.get("features", {}),
        }

    def generate_suggestions(self, crop_key: str, user_inputs: dict[str, float]) -> dict:
        """Compare farmer inputs against genuine dataset quartiles to create tailored advice."""
        normalized = crop_key.strip().lower()
        profile = self.profiles.get(normalized, {})
        features_stats = profile.get("features", {})

        comparison: list[dict] = []
        suggestions: list[dict] = []
        optimal_count = 0

        for param_key in ("N", "P", "K", "ph", "rainfall", "humidity", "temperature"):
            spec = CROP_PARAMETER_SPECS[param_key]
            stat = features_stats.get(param_key)
            user_val = float(user_inputs[param_key])

            if not stat:
                continue

            q25, mean_val, q75 = stat["q25"], stat["mean"], stat["q75"]
            if user_val < q25:
                status = "low"
            elif user_val > q75:
                status = "high"
            else:
                status = "optimal"
                optimal_count += 1

            comparison.append(
                {
                    "key": param_key,
                    "label": spec["label"],
                    "unit": spec["unit"],
                    "user_value": round(user_val, 2),
                    "ideal_low": q25,
                    "ideal_mean": mean_val,
                    "ideal_high": q75,
                    "dataset_min": stat["min"],
                    "dataset_max": stat["max"],
                    "status": status,
                }
            )

            advice = self._build_parameter_advice(
                crop_name=CROP_CATALOG.get(normalized, {}).get("display_name", normalized.title()),
                param_key=param_key,
                status=status,
                user_val=user_val,
                q25=q25,
                q75=q75,
                unit=spec["unit"],
            )
            suggestions.append(advice)

        # Put actionable adjustments ("low" / "high") first, followed by "optimal" confirmations
        priority_order = {"low": 0, "high": 1, "optimal": 2}
        suggestions.sort(key=lambda item: priority_order.get(item["status"], 3))

        return {
            "comparison": comparison,
            "suggestions": suggestions,
            "optimal_count": optimal_count,
            "total_parameters": len(comparison),
        }

    @staticmethod
    def _build_parameter_advice(
        crop_name: str,
        param_key: str,
        status: str,
        user_val: float,
        q25: float,
        q75: float,
        unit: str,
    ) -> dict:
        """Create clear, practical agronomic guidance grounded in dataset quartiles."""
        category_map = {
            "N": ("Soil Nutrients", "Nitrogen (N)"),
            "P": ("Soil Nutrients", "Phosphorus (P)"),
            "K": ("Soil Nutrients", "Potassium (K)"),
            "ph": ("Soil Chemistry", "Soil pH"),
            "rainfall": ("Water & Irrigation", "Rainfall"),
            "humidity": ("Climate Management", "Relative Humidity"),
            "temperature": ("Climate Management", "Temperature"),
        }
        category, title = category_map[param_key]
        ideal_str = f"{q25:g}–{q75:g} {unit}"

        messages = {
            "N": {
                "low": f"Entered Nitrogen ({user_val:g} {unit}) is below {crop_name}'s typical core ({ideal_str}). Consider organic compost, farmyard manure, or split nitrogen top-dressing.",
                "high": f"Entered Nitrogen ({user_val:g} {unit}) exceeds {crop_name}'s typical core ({ideal_str}). Avoid excess urea to prevent excessive leafy growth or lodging.",
                "optimal": f"Nitrogen ({user_val:g} {unit}) sits comfortably inside {crop_name}'s core dataset range ({ideal_str}).",
            },
            "P": {
                "low": f"Phosphorus ({user_val:g} {unit}) is below the typical range ({ideal_str}). Incorporate rock phosphate or DAP near root zones before sowing to support early root development.",
                "high": f"Phosphorus ({user_val:g} {unit}) is above the typical range ({ideal_str}). Skip heavy phosphate fertilizers this cycle and maintain micronutrient balance.",
                "optimal": f"Phosphorus ({user_val:g} {unit}) aligns well with {crop_name}'s observed core ({ideal_str}).",
            },
            "K": {
                "low": f"Potassium ({user_val:g} {unit}) is below {crop_name}'s core range ({ideal_str}). Wood ash, composted crop residues, or potash can strengthen drought and disease tolerance.",
                "high": f"Potassium ({user_val:g} {unit}) is above {crop_name}'s core range ({ideal_str}). Additional potash supplementation is unnecessary this season.",
                "optimal": f"Potassium ({user_val:g} {unit}) matches {crop_name}'s healthy baseline ({ideal_str}).",
            },
            "ph": {
                "low": f"Soil pH ({user_val:g}) is more acidic than {crop_name}'s typical core ({ideal_str}). Consider agricultural lime and organic matter to gently buffer soil acidity.",
                "high": f"Soil pH ({user_val:g}) is more alkaline than {crop_name}'s typical core ({ideal_str}). Organic compost, green manuring, or gypsum can improve nutrient availability.",
                "optimal": f"Soil pH ({user_val:g}) falls within {crop_name}'s favorable core range ({ideal_str}) for nutrient uptake.",
            },
            "rainfall": {
                "low": f"Rainfall ({user_val:g} {unit}) is lower than {crop_name}'s typical range ({ideal_str}). Plan supplemental drip or furrow irrigation and surface mulching to conserve moisture.",
                "high": f"Rainfall ({user_val:g} {unit}) is higher than {crop_name}'s typical range ({ideal_str}). Ensure raised beds or drainage channels to prevent root waterlogging.",
                "optimal": f"Rainfall ({user_val:g} {unit}) aligns closely with {crop_name}'s natural moisture profile ({ideal_str}).",
            },
            "humidity": {
                "low": f"Humidity ({user_val:g}{unit}) is drier than {crop_name}'s core range ({ideal_str}). Mulching and morning irrigation help reduce transpiration stress.",
                "high": f"Humidity ({user_val:g}{unit}) is higher than {crop_name}'s core range ({ideal_str}). Maintain proper plant spacing and airflow to lower foliar fungal risk.",
                "optimal": f"Humidity ({user_val:g}{unit}) matches {crop_name}'s typical climate envelope ({ideal_str}).",
            },
            "temperature": {
                "low": f"Temperature ({user_val:g} {unit}) is cooler than {crop_name}'s typical core ({ideal_str}). Consider sowing slightly later in the warm window or using dark mulch.",
                "high": f"Temperature ({user_val:g} {unit}) is warmer than {crop_name}'s typical core ({ideal_str}). Prioritize soil moisture conservation and heat-tolerant field scheduling.",
                "optimal": f"Temperature ({user_val:g} {unit}) sits squarely within {crop_name}'s preferred thermal window ({ideal_str}).",
            },
        }

        return {
            "category": category,
            "parameter": param_key,
            "title": title,
            "status": status,
            "user_value": round(user_val, 2),
            "unit": unit,
            "ideal_range": ideal_str,
            "message": messages[param_key][status],
        }
