"""Run the pipeline and API cases.  Usage: python src/run_cases.py dev"""
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

import prepare_data as prep
from api import app
from features import FEATURES, FORBIDDEN, NOT_FEATURES, TARGET

ROOT = Path(__file__).resolve().parents[1]


def read_raw(name):
    return pd.read_csv(ROOT / "data" / "raw" / name, encoding="utf-8-sig")


def removed_by(row, step):
    prep.quality_log.clear()
    out = prep.build_orders(row)
    return out.empty and any(s == step and n >= 1 for s, n, _ in prep.quality_log)


def check_data(case, orders, clean):
    check, order_id = case["check"], case["order_id"]
    row = orders[orders["order_id"] == order_id]
    kept = clean[clean["order_id"] == order_id]
    if len(row) != 1:
        return False
    if check in ("canceled_order", "not_delivered_order"):
        return removed_by(row, "orders:status") and kept.empty
    if check == "missing_delivery_date":
        return removed_by(row, "orders:missing_date") and kept.empty
    if check == "delivery_before_purchase":
        bad = row.copy()
        before = pd.to_datetime(bad["order_purchase_timestamp"]) - pd.Timedelta(days=1)
        bad["order_delivered_customer_date"] = before.astype(str)
        bad["order_status"] = "delivered"
        return removed_by(bad, "orders:impossible_date")
    if check == "duplicate_order_row":
        return len(prep.build_orders(pd.concat([row, row]))) == 1
    if len(kept) != 1:
        return False
    if check == "zero_weight_product":
        return bool(kept["total_weight_g"].isna().iloc[0])
    if check == "multiple_items":
        items = read_raw("olist_order_items_dataset.csv")
        total = items.loc[items["order_id"] == order_id, "price"].sum()
        return abs(kept["total_price"].iloc[0] - total) < 0.01
    if check == "multiple_payments":
        pays = read_raw("olist_order_payments_dataset.csv")
        total = pays.loc[pays["order_id"] == order_id, "payment_value"].sum()
        return abs(kept["payment_value"].iloc[0] - total) < 0.01
    raise ValueError(f"unknown data check: {check}")


def check_leakage(case):
    banned = {
        "no_forbidden_in_features": set(FORBIDDEN),
        "target_not_in_features": {TARGET},
        "id_and_timestamp_not_in_features": set(NOT_FEATURES),
    }[case["check"]]
    return not banned & set(FEATURES)


def check_api(case, client):
    response = client.post("/predict", json=case["payload"])
    code, body = response.status_code, response.json()
    if case["tag"] in ("bad_input", "leakage"):
        return code == 422 and bool(body.get("details")), f"HTTP {code}"
    ok = code == 200 and 0 <= body.get("late_probability", -1) <= 1
    if ok and case["tag"] == "unseen":
        ok = any(w.startswith("unseen") for w in body["warnings"])
    if ok and case["tag"] == "extreme":
        ok = any("outside the training range" in w for w in body["warnings"])
    return ok, f"HTTP {code}, warnings: {len(body.get('warnings', []))}"


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("dev", "hidden"):
        raise SystemExit("Usage: python src/run_cases.py dev")
    split = sys.argv[1]
    report = ROOT / "reports" / f"cases_{split}.md"
    if split == "hidden" and report.exists():
        raise SystemExit("Hidden cases were already run. Do not run them again.")

    text = (ROOT / "cases" / f"{split}.jsonl").read_text(encoding="utf-8")
    cases = [json.loads(line) for line in text.splitlines() if line.strip()]
    orders = read_raw("olist_orders_dataset.csv")
    clean = pd.read_csv(ROOT / "data" / "processed" / "orders_clean.csv")
    client = TestClient(app)

    rows = []
    for case in cases:
        note = ""
        try:
            if case["tag"] == "data":
                with redirect_stdout(io.StringIO()):  # hide cleaning logs
                    ok = check_data(case, orders, clean)
            elif "payload" in case:
                ok, note = check_api(case, client)
            else:
                ok = check_leakage(case)
        except Exception as error:  # a crash is a failed case
            ok, note = False, f"{type(error).__name__}: {error}"
        rows.append((case, bool(ok), note))
        print(f"{'PASS' if ok else 'FAIL'}  {case['id']}  {case['tag']}  "
              f"{case['check']}  {note}")

    passed = sum(ok for _, ok, _ in rows)
    lines = [f"# {split} cases: {passed}/{len(rows)} passed", "",
             "| id | tag | check | expected | result | note |",
             "|---|---|---|---|---|---|"]
    lines += [f"| {c['id']} | {c['tag']} | {c['check']} | {c['expected']} | "
              f"{'pass' if ok else 'FAIL'} | {note} |" for c, ok, note in rows]
    report.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n{split.upper()} CASES: {passed}/{len(rows)} passed")


if __name__ == "__main__":
    main()