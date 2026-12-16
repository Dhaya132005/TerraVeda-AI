"""Integration tests for Stage 2 Flask app factory and Landing Page."""

from app import create_app


def test_app_factory_loads_ml_metadata():
    app = create_app("testing")
    assert app.config["TESTING"] is True
    ml_meta = app.config.get("ML_METADATA", {})
    assert ml_meta.get("dataset_rows") == 2200
    assert len(ml_meta.get("classes", [])) == 22


def test_health_endpoint():
    app = create_app("testing")
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["ml_metadata_loaded"] is True
    assert data["crop_classes"] == 22


def test_landing_page_renders_required_sections_and_real_metrics():
    app = create_app("testing")
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    # Core brand & sections
    assert "TerraVeda AI" in html
    assert "Get Started" in html
    assert "How It Works" in html
    assert "Platform Capabilities" in html
    assert "Random Forest" in html

    # Genuine dataset & model metrics from crop_metadata.json
    assert "2200" in html
    assert "99.55%" in html
    assert "99.38%" in html
    assert "Rainfall (mm)" in html


def test_static_assets_accessible():
    app = create_app("testing")
    client = app.test_client()
    for asset_path in [
        "/static/css/tokens.css",
        "/static/css/base.css",
        "/static/css/pages.css",
        "/static/js/main.js",
        "/static/images/hero/hero-terrace.jpg",
        "/static/images/hero/soil-telemetry-still-life.jpg",
    ]:
        res = client.get(asset_path)
        assert res.status_code == 200, f"Expected 200 for {asset_path}, got {res.status_code}"


def test_404_error_handler_renders_custom_page():
    app = create_app("testing")
    client = app.test_client()
    response = client.get("/nonexistent-route-stage2")
    assert response.status_code == 404
    html = response.get_data(as_text=True)
    assert "404" in html
    assert "Return to Landing Page" in html
