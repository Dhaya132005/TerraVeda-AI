"""Integration tests for Stage 6 Farmer Dashboard and Prediction History."""

import json
import re

from app import create_app


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _register(client, name: str, email: str):
    reg_html = client.get("/register").get_data(as_text=True)
    csrf = _extract_csrf(reg_html)
    return client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": name,
            "email": email,
            "password": "CropPass2026",
            "confirm_password": "CropPass2026",
        },
        follow_redirects=True,
    )


def _submit_prediction(client, params: dict) -> str:
    predict_html = client.get("/predict").get_data(as_text=True)
    csrf = _extract_csrf(predict_html)
    res = client.post("/predict", data={"csrf_token": csrf, **params})
    assert res.status_code == 302
    return res.headers["Location"]


def test_dashboard_and_history_require_authentication(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()

    for route in ("/dashboard", "/history"):
        res = client.get(route)
        assert res.status_code == 302
        assert "/login" in res.headers["Location"]


def test_dashboard_and_history_empty_then_populated_and_isolated(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()

    # Registration lands on Dashboard with clean empty state
    dash_res = _register(client, "Priya Menon", "priya@farm.org")
    assert dash_res.status_code == 200
    dash_html = dash_res.get_data(as_text=True)
    assert "Welcome back, Priya Menon" in dash_html
    assert "No Crop Analyses Recorded Yet" in dash_html

    empty_hist = client.get("/history")
    assert empty_hist.status_code == 200
    assert "Your Prediction History Is Empty" in empty_hist.get_data(as_text=True)

    # Submit two genuine predictions: Rice and Apple
    rice_url = _submit_prediction(
        client,
        {"N": "90", "P": "42", "K": "43", "ph": "6.5", "temperature": "20.88", "humidity": "82.0", "rainfall": "202.94"},
    )
    apple_url = _submit_prediction(
        client,
        {"N": "22", "P": "132", "K": "200", "ph": "5.9", "temperature": "22.6", "humidity": "92.0", "rainfall": "112.0"},
    )

    # Verify Dashboard analytics reflect both predictions
    populated_dash = client.get("/dashboard").get_data(as_text=True)
    assert "Recent Activity" in populated_dash
    assert "Rice" in populated_dash
    assert "Apple" in populated_dash
    assert rice_url.split("/")[-1] in populated_dash
    assert apple_url.split("/")[-1] in populated_dash

    chart_match = re.search(
        r'<script id="dashboard-chart-payload" type="application/json">(.*?)</script>',
        populated_dash,
        re.DOTALL,
    )
    assert chart_match is not None
    chart_payload = json.loads(chart_match.group(1))
    assert sum(chart_payload["distribution"]["counts"]) == 2
    assert len(chart_payload["trend"]["N"]) == 2

    # Verify History page listing, search, crop filter, sort, and detail link
    full_hist = client.get("/history").get_data(as_text=True)
    assert "Showing <strong>2</strong> of <strong>2</strong>" in full_hist
    assert apple_url in full_hist
    assert rice_url in full_hist

    # Search by botanical name
    search_res = client.get("/history?q=Oryza").get_data(as_text=True)
    assert "Showing <strong>1</strong> of <strong>2</strong>" in search_res
    assert rice_url in search_res
    assert apple_url not in search_res

    # Filter by crop dropdown
    filter_res = client.get("/history?crop=apple&sort=highest_confidence").get_data(as_text=True)
    assert "Showing <strong>1</strong> of <strong>2</strong>" in filter_res
    assert apple_url in filter_res
    assert rice_url not in filter_res

    # No-match filter state
    none_res = client.get("/history?q=nonexistentcropname").get_data(as_text=True)
    assert "No Matching Predictions Found" in none_res

    # Detailed view reachable from history
    assert client.get(apple_url).status_code == 200

    # Static assets accessible
    assert client.get("/static/css/dashboard.css").status_code == 200
    assert client.get("/static/js/dashboard_charts.js").status_code == 200

    # Farmer isolation: second farmer cannot see Priya's history or dashboard data
    csrf_out = _extract_csrf(full_hist)
    client.post("/logout", data={"csrf_token": csrf_out})
    _register(client, "Second Farmer", "second@farm.org")
    second_dash = client.get("/dashboard").get_data(as_text=True)
    assert "No Crop Analyses Recorded Yet" in second_dash
    second_hist = client.get("/history").get_data(as_text=True)
    assert "Your Prediction History Is Empty" in second_hist
