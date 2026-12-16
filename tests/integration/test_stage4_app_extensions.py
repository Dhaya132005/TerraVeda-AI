"""Integration tests verifying Stage 4 ML and knowledge services inside Flask."""

import pandas as pd

from app import create_app


def test_flask_loads_ml_and_crop_knowledge_services():
    app = create_app("testing")
    assert app.extensions["ml_service"] is not None
    assert app.extensions["crop_knowledge"] is not None

    client = app.test_client()
    health_res = client.get("/health")
    assert health_res.status_code == 200
    payload = health_res.get_json()
    assert payload["ml_model_loaded"] is True
    assert payload["crop_catalog_loaded"] is True
    assert payload["crop_classes"] == 22


def test_end_to_end_service_pipeline_and_crop_svg_assets():
    app = create_app("testing")
    client = app.test_client()

    # Load one genuine sample per representative crop category from raw dataset
    df = pd.read_csv("data/raw/Crop_recommendation.csv")
    samples = {}
    for crop in ("rice", "chickpea", "apple", "cotton", "coffee"):
        row = df[df["label"] == crop].iloc[0]
        samples[crop] = {
            "N": float(row["N"]),
            "P": float(row["P"]),
            "K": float(row["K"]),
            "temperature": float(row["temperature"]),
            "humidity": float(row["humidity"]),
            "ph": float(row["ph"]),
            "rainfall": float(row["rainfall"]),
        }

    with app.app_context():
        ml_service = app.extensions["ml_service"]
        knowledge = app.extensions["crop_knowledge"]

        for expected_crop, params in samples.items():
            prediction = ml_service.predict(params)
            assert prediction["recommended_crop"] == expected_crop
            details = knowledge.get_crop_details(prediction["recommended_crop"])
            advice = knowledge.generate_suggestions(prediction["recommended_crop"], prediction["inputs"])

            assert details["crop_key"] == expected_crop
            assert len(advice["suggestions"]) == 7
            assert client.get(f"/static/{details['image_path']}").status_code == 200
