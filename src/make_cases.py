"""Step 2b: write 30 pipeline and API cases (20 dev, 10 hidden)."""
import json
from pathlib import Path

import pandas as pd

from features import FEATURES

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
CASES = ROOT / "cases"
HIDDEN_START = json.loads(
    (ROOT / "reports" / "split_info.json").read_text(encoding="utf-8")
)["hidden_start"]
cases = []


def add(split, tag, check, expected, source, **extra):
    cases.append({"id": f"c{len(cases) + 1:02d}", "split": split, "tag": tag,
                  "check": check, "expected": expected, "source": source, **extra})


def read_raw(name):
    return pd.read_csv(RAW / name, encoding="utf-8-sig")


def payload(frame):
    """One real row as an API input (missing values become null)."""
    row = frame.dropna(subset=FEATURES).sample(1, random_state=42)
    return json.loads(row[FEATURES].to_json(orient="records"))[0]


def data_cases():
    orders = read_raw("olist_orders_dataset.csv")
    items = read_raw("olist_order_items_dataset.csv")
    pays = read_raw("olist_order_payments_dataset.csv")
    products = read_raw("olist_products_dataset.csv")
    clean_ids = set(pd.read_csv(OUT / "orders_clean.csv")["order_id"])
    is_new = orders["order_purchase_timestamp"] >= HIDDEN_START

    def real(split, ids, check, expected):
        pool = orders[is_new if split == "hidden" else ~is_new]
        found = sorted(set(pool["order_id"]) & set(ids))
        if not found:
            raise SystemExit(f"No real order found for: {split} / {check}")
        add(split, "data", check, expected, "real", order_id=found[0])

    delivered = orders["order_status"] == "delivered"
    zero_ids = products.loc[products["product_weight_g"] <= 0, "product_id"]
    zero_orders = set(items.loc[items["product_id"].isin(zero_ids), "order_id"])
    many_items = items["order_id"][items["order_id"].duplicated()]
    many_pays = pays["order_id"][pays["order_id"].duplicated()]

    real("dev", orders.loc[orders["order_status"] == "canceled", "order_id"],
         "canceled_order", "removed; logged under orders:status")
    real("dev", orders.loc[delivered & orders["order_delivered_customer_date"].isna(),
                           "order_id"],
         "missing_delivery_date", "removed; logged under orders:missing_date")
    add("dev", "data", "duplicate_order_row", "exactly one row kept", "synthetic",
        order_id=sorted(clean_ids)[0])
    # zero weight orders can be in any period, so no period filter here
    zero_found = sorted(zero_orders & clean_ids)
    add("dev", "data", "zero_weight_product",
        "total_weight_g is missing, order kept",
        "real" if zero_found else "synthetic",
        order_id=zero_found[0] if zero_found else sorted(clean_ids)[0])
    real("dev", set(many_items) & clean_ids, "multiple_items",
         "one row; total_price equals sum of item prices")

    real("hidden", orders.loc[~delivered, "order_id"],
         "not_delivered_order", "removed; logged under orders:status")
    real("hidden", set(many_pays) & clean_ids, "multiple_payments",
         "one row; payment_value equals sum of payments")
    add("hidden", "data", "delivery_before_purchase",
        "removed; logged under orders:impossible_date", "synthetic",
        order_id=sorted(clean_ids)[-1])


def main():
    if (CASES / "hidden.jsonl").exists():
        raise SystemExit("Cases already exist. Do not regenerate.")
    train = pd.read_csv(OUT / "train.csv")
    val = pd.read_csv(OUT / "validation.csv")
    hidden = pd.read_csv(OUT / "hidden.csv")

    data_cases()

    for check in ["no_forbidden_in_features", "target_not_in_features",
                  "id_and_timestamp_not_in_features"]:
        add("dev", "leakage", check, "test passes: column not in FEATURES", "real")
    leaked = payload(hidden)
    leaked["order_delivered_customer_date"] = "2018-07-01 10:00:00"
    add("hidden", "leakage", "post_order_field_in_api", "HTTP 422", "synthetic",
        payload=leaked)

    for split, frame, count in [("dev", val, 4), ("hidden", hidden, 2)]:
        rows = frame.dropna(subset=FEATURES).sample(count, random_state=7)
        for row in json.loads(rows[FEATURES].to_json(orient="records")):
            add(split, "valid_input", "predict",
                "HTTP 200 with prediction and probability", "real", payload=row)

    base = payload(train)

    def changed(**values):
        return {**base, **values}

    def without(field):
        return {k: v for k, v in base.items() if k != field}

    for split, check, body in [
        ("dev", "missing_total_freight", without("total_freight")),
        ("dev", "wrong_type_n_items", changed(n_items="abc")),
        ("dev", "negative_freight", changed(total_freight=-5)),
        ("hidden", "missing_customer_state", without("customer_state")),
        ("hidden", "negative_weight", changed(total_weight_g=-100)),
    ]:
        add(split, "bad_input", check, "HTTP 422, clear error, no crash",
            "synthetic", payload=body)

    warn = "HTTP 200 with warning, no crash"
    new_val = val[~val["main_seller_id"].isin(train["main_seller_id"])]
    add("dev", "unseen", "new_seller", warn, "real", payload=payload(new_val))
    add("dev", "unseen", "new_category", warn, "synthetic",
        payload=changed(main_category="flying_cars"))
    add("dev", "unseen", "new_state", warn, "synthetic",
        payload=changed(customer_state="XX"))
    seen = pd.concat([train, val])["main_seller_id"]
    new_hidden = hidden[~hidden["main_seller_id"].isin(seen)]
    add("hidden", "unseen", "new_seller", warn, "real", payload=payload(new_hidden))

    for split, check, body in [
        ("dev", "huge_weight", changed(total_weight_g=1_000_000)),
        ("dev", "huge_distance", changed(max_distance_km=20000)),
        ("hidden", "huge_estimated_days", changed(estimated_days=1000)),
    ]:
        add(split, "extreme", check, warn, "synthetic", payload=body)

    CASES.mkdir(exist_ok=True)
    for split in ["dev", "hidden"]:
        lines = [json.dumps(c) for c in cases if c["split"] == split]
        (CASES / f"{split}.jsonl").write_text("\n".join(lines) + "\n",
                                              encoding="utf-8")
        print(f"Saved: cases/{split}.jsonl ({len(lines)} cases)")


if __name__ == "__main__":
    main()+S+S