import json

import pytest
from fastapi.testclient import TestClient

from api import app

client = TestClient(app)
ORDER = {
    "main_seller_id": "unknown-seller", "main_seller_state": "SP",
    "customer_state": "RJ", "main_category": "toys", "n_items": 1,
    "n_sellers": 1, "total_price": 100, "total_freight": 15,
    "total_weight_g": 500, "total_volume_cm3": 4000, "max_distance_km": 350,
    "payment_type": "credit_card", "n_payment_types": 1, "max_installments": 2,
    "payment_value": 115, "estimated_days": 20, "purchase_month": 3,
    "purchase_weekday": 1, "estimated_month": 4, "estimated_weekday": 0,
}


def test_health():
    assert client.get("/health").status_code == 200


def test_valid_order():
    response = client.post("/predict", json=ORDER)
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["late_probability"] <= 1
    assert body["late_flag"] in (True, False)
    assert body["reasons"]


def test_null_optional_value():
    response = client.post("/predict", json={**ORDER, "total_weight_g": None})
    assert response.status_code == 200
    assert "missing value for total_weight_g" in response.json()["warnings"]


def test_unseen_seller_warns():
    warnings = client.post("/predict", json=ORDER).json()["warnings"]
    assert any("main_seller_id" in w for w in warnings)


@pytest.mark.parametrize("change", [
    {"total_freight": -5}, {"n_items": "abc"}, {"purchase_month": 13},
    {"customer_state": ""}, {"order_delivered_customer_date": "2018-01-01"},
])
def test_bad_value_rejected(change):
    assert client.post("/predict", json={**ORDER, **change}).status_code == 422


def test_missing_field_rejected():
    body = {k: v for k, v in ORDER.items() if k != "total_freight"}
    assert client.post("/predict", json=body).status_code == 422


def test_non_finite_number_rejected():
    text = json.dumps({**ORDER, "total_price": float("inf")})
    response = client.post("/predict", content=text,
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 422