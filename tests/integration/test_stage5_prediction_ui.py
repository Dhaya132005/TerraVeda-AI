"""Integration tests for Stage 5 Crop Prediction Form, Result Page, and Chart data."""

import json
import re

from app import create_app


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None
    return match.group(1)


def _register_and_login(client, name: str, email: str):
    reg_html = client.get("/register").get_data(as_text=True)
    csrf = _extract_csrf(reg_html)
    res = client.post(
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
    assert res.status_code == 200
    return res


def test_predict_and_result_require_authentication(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()

    res_predict = client.get("/predict")
    assert res_predict.status_code == 302
    assert "/login" in res_predict.headers["Location"]

    res_result = client.get("/predictions/some-nonexistent-id")
    assert res_result.status_code == 302
    assert "/login" in res_result.headers["Location"]


def test_predict_form_validation_errors_preserve_input(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()
    _register_and_login(client, "Meera Nair", "meera@farm.org")

    predict_html = client.get("/predict").get_data(as_text=True)
    for field_name in ("N", "P", "K", "ph", "temperature", "humidity", "rainfall"):
        assert f'name="{field_name}"' in predict_html

    csrf = _extract_csrf(predict_html)
    bad_post = client.post(
        "/predict",
        data={
            "csrf_token": csrf,
            "N": "90",
            "P": "bad-num",
            "K": "43",
            "ph": "18.5",
            "temperature": "22.0",
            "humidity": "82.0",
            "rainfall": "200.0",
        },
    )
    assert bad_post.status_code == 200
    html = bad_post.get_data(as_text=True)
    assert "must be a valid number" in html
    assert "must be between 0 and 14" in html
    assert not (tmp_path / "predictions.json").exists() or json.loads(
        (tmp_path / "predictions.json").read_text(encoding="utf-8")
    ) == []


def test_full_prediction_submission_result_page_and_isolation(tmp_path):
    app = create_app("testing", test_config={"LOCAL_STORE_DIR": tmp_path})
    client = app.test_client()
    _register_and_login(client, "Arjun Rao", "arjun@farm.org")

    predict_html = client.get("/predict").get_data(as_text=True)
    csrf = _extract_csrf(predict_html)

    post_res = client.post(
        "/predict",
        data={
            "csrf_token": csrf,
            "N": "90",
            "P": "42",
            "K": "43",
            "ph": "6.5",
            "temperature": "20.88",
            "humidity": "82.0",
            "rainfall": "202.94",
        },
    )
    assert post_res.status_code == 302
    result_location = post_res.headers["Location"]
    assert "/predictions/" in result_location

    result_res = client.get(result_location)
    assert result_res.status_code == 200
    result_html = result_res.get_data(as_text=True)

    assert "Rice" in result_html
    assert "Oryza sativa" in result_html
    assert "Model Confidence:" in result_html
    assert "grain-cereal.svg" in result_html
    assert "Tailored Farming Suggestions for Rice" in result_html

    # Verify embedded Chart.js JSON payload is valid and complete
    chart_match = re.search(
        r'<script id="chart-payload" type="application/json">(.*?)</script>',
        result_html,
        re.DOTALL,
    )
    assert chart_match is not None
    chart_data = json.loads(chart_match.group(1))
    assert len(chart_data["radar"]["labels"]) == 7
    assert chart_data["probabilities"]["labels"][0] == "Rice"
    assert chart_data["probabilities"]["scores"][0] > 50

    # Verify static assets for Stage 5 return 200 OK
    for asset in (
        "/static/css/crop.css",
        "/static/js/prediction_form.js",
        "/static/js/charts.js",
    ):
        assert client.get(asset).status_code == 200

    # Log out and verify a second farmer cannot access Arjun's prediction URL
    csrf_out = _extract_csrf(result_html)
    client.post("/logout", data={"csrf_token": csrf_out})
    _register_and_login(client, "Other Farmer", "other@farm.org")
    assert client.get(result_location).status_code == 404
