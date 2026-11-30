import numpy as np
import pandas as pd

import prepare_data as prep


def orders(delivered, status="delivered"):
    return pd.DataFrame({
        "order_id": ["a"], "customer_id": ["c"], "order_status": [status],
        "order_purchase_timestamp": ["2018-01-01 10:00:00"],
        "order_delivered_customer_date": [delivered],
        "order_estimated_delivery_date": ["2018-01-10 00:00:00"],
    })


def test_same_day_delivery_is_not_late():
    assert prep.build_orders(orders("2018-01-10 23:00:00"))["late"].iloc[0] == 0


def test_next_day_delivery_is_late():
    assert prep.build_orders(orders("2018-01-11 01:00:00"))["late"].iloc[0] == 1


def test_canceled_order_removed():
    assert prep.build_orders(orders("2018-01-05", "canceled")).empty


def test_missing_date_removed():
    assert prep.build_orders(orders(None)).empty


def test_delivery_before_purchase_removed():
    assert prep.build_orders(orders("2017-12-01")).empty


def test_distance_zero_and_positive():
    assert prep.haversine_km(-23.5, -46.6, -23.5, -46.6) == 0
    assert 300 < prep.haversine_km(-23.55, -46.63, -22.91, -43.17) < 420


def test_partial_weight_becomes_missing():
    items = pd.DataFrame({
        "order_id": ["a", "a"], "order_item_id": [1, 2], "price": [10.0, 20.0],
        "freight_value": [1.0, 2.0], "seller_id": ["s", "s"],
        "seller_state": ["SP", "SP"], "category": ["x", "y"],
        "product_weight_g": [100.0, np.nan], "volume_cm3": [8.0, 8.0],
        "distance_km": [5.0, 5.0],
    })
    result = prep.aggregate_items(items)
    assert len(result) == 1
    assert np.isnan(result["total_weight_g"].iloc[0])
    assert result["total_price"].iloc[0] == 30
    assert result["main_category"].iloc[0] == "y"