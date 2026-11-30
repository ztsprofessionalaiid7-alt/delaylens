import json
from pathlib import Path

from api import Order
from features import FEATURES, FORBIDDEN, NOT_FEATURES

ROOT = Path(__file__).resolve().parents[1]


def test_no_forbidden_feature():
    assert not set(FEATURES) & (set(FORBIDDEN) | set(NOT_FEATURES))


def test_api_fields_match_features():
    assert set(Order.model_fields) == set(FEATURES)


def test_split_is_in_time_order():
    info = json.loads((ROOT / "reports" / "split_info.json").read_text("utf-8"))
    assert info["train"]["to"] < info["validation"]["from"]
    assert info["validation"]["to"] < info["hidden"]["from"]