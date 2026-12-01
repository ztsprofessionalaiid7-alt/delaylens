"""Step 5a: prepare small dashboard files from the validation period."""
from pathlib import Path

import joblib
import pandas as pd

from model_utils import explain, prepare_x

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard"


def main():
    OUT.mkdir(exist_ok=True)
    bundle = joblib.load(ROOT / "models" / "model.joblib")
    val = pd.read_csv(ROOT / "data" / "processed" / "validation.csv")
    val["risk"] = bundle["model"].predict_proba(prepare_x(val))[:, 1]
    val["flagged"] = val["risk"] >= bundle["threshold"]

    sellers = val.groupby("main_seller_id").agg(
        seller_state=("main_seller_state", "first"),
        orders=("order_id", "count"),
        average_risk=("risk", "mean"),
        flagged_share=("flagged", "mean"),
        actual_late_rate=("late", "mean"),
    ).reset_index()
    sellers.sort_values("average_risk", ascending=False).to_csv(
        OUT / "seller_risk.csv", index=False)

    top = val.sort_values("risk", ascending=False).head(200)
    rows = []
    for i in range(len(top)):
        row = top.iloc[[i]]
        _, reasons = explain(bundle, row, top=3)
        item = row.iloc[0]
        rows.append({
            "order_id": item["order_id"],
            "main_seller_id": item["main_seller_id"],
            "risk": item["risk"],
            "actual_late": int(item["late"]),
            "reasons": "; ".join(
                f"{r['feature']}={r['value']} ({r['effect']:+.3f})" for r in reasons),
        })
    pd.DataFrame(rows).to_csv(OUT / "order_risk.csv", index=False)
    print(f"Saved: dashboard/seller_risk.csv ({len(sellers)} sellers)")
    print(f"Saved: dashboard/order_risk.csv ({len(rows)} orders)")


if __name__ == "__main__":
    main()