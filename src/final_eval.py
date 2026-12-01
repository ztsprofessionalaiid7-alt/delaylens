"""Step 5b: ONE TIME hidden test, drift check and failure analysis."""
import hashlib
import json
import subprocess
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from features import TARGET
from model_utils import CATEGORICAL, NUMERIC, prepare_x
from train import (COST_FALSE_ALARM, COST_MISSED_LATE, evaluate,
                   rule_score)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FINAL = REPORTS / "final_hidden.md"


def check_frozen():
    if FINAL.exists():
        raise SystemExit("Hidden test was already run. Do not run it again.")
    status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout
    if status.strip():
        raise SystemExit("Commit everything first (freeze):\n" + status)
    info = json.loads((REPORTS / "split_info.json").read_text("utf-8"))
    for name in ["validation", "hidden"]:
        digest = hashlib.sha256((DATA / f"{name}.csv").read_bytes()).hexdigest()
        if digest != info[name]["sha256"]:
            raise SystemExit(f"{name}.csv changed since the split")


def metrics(y, score, threshold):
    flag = score >= threshold
    tp = int((flag & (y == 1)).sum())
    return {
        "recall": tp / max(int((y == 1).sum()), 1),
        "precision": tp / max(int(flag.sum()), 1),
        "flagged": float(flag.mean()),
    }


def psi(old, new):
    old = np.clip(old / old.sum(), 1e-4, None)
    new = np.clip(new / new.sum(), 1e-4, None)
    return float(((new - old) * np.log(new / old)).sum())


def drift_table(x_val, x_hid):
    rows = []
    for col in NUMERIC:
        edges = np.unique(x_val[col].dropna().quantile(np.linspace(0, 1, 11)))
        edges = np.concatenate([[-np.inf], edges[1:-1], [np.inf]])
        counts = [np.append(np.histogram(x[col].dropna(), edges)[0],
                            x[col].isna().sum()) for x in (x_val, x_hid)]
        rows.append((col, psi(counts[0].astype(float), counts[1].astype(float))))
    for col in CATEGORICAL:
        keep = x_val[col].value_counts().head(20).index
        a = x_val[col].where(x_val[col].isin(keep), "other").value_counts()
        b = x_hid[col].where(x_hid[col].isin(keep), "other").value_counts()
        keys = a.index.union(b.index)
        rows.append((col, psi(a.reindex(keys, fill_value=0).to_numpy(float),
                              b.reindex(keys, fill_value=0).to_numpy(float))))
    return sorted(rows, key=lambda r: -r[1])


def group_table(frame, column, minimum=100):
    lines = [f"## By {column}", "",
             "| group | orders | late | missed late | recall | precision |",
             "|---|---|---|---|---|---|"]
    rows = []
    for key, g in frame.groupby(column, observed=True):
        if len(g) < minimum:
            continue
        late = int(g["late"].sum())
        tp = int((g["flag"] & (g["late"] == 1)).sum())
        recall = tp / late if late else float("nan")
        precision = tp / g["flag"].sum() if g["flag"].sum() else float("nan")
        rows.append((late - tp, f"| {key} | {len(g)} | {late} | {late - tp} | "
                                f"{recall:.1%} | {precision:.1%} |"))
    lines += [text for _, text in sorted(rows, key=lambda r: -r[0])[:10]]
    return lines + [""]


def main():
    check_frozen()
    bundle = joblib.load(ROOT / "models" / "model.joblib")
    model, threshold = bundle["model"], bundle["threshold"]
    val = pd.read_csv(DATA / "validation.csv")
    hid = pd.read_csv(DATA / "hidden.csv")
    x_val, x_hid = prepare_x(val), prepare_x(hid)
    y_val, y_hid = val[TARGET].to_numpy(), hid[TARGET].to_numpy()

    results = {}
    for name, x, y in [("validation", x_val, y_val), ("hidden", x_hid, y_hid)]:
        score = model.predict_proba(x)[:, 1]
        row, _ = evaluate("model", y, score)
        flag = score >= threshold
        cost = int(((~flag) & (y == 1)).sum() * COST_MISSED_LATE
                   + (flag & (y == 0)).sum() * COST_FALSE_ALARM)
        results[name] = {
            "pr_auc": row["pr_auc"], "late_rate": float(y.mean()),
            "rule_pr_auc": evaluate("rule", y, rule_score(x))[0]["pr_auc"],
            "cost": cost,
            "cost_all_on_time": int(y.sum() * COST_MISSED_LATE),
            **metrics(y, score, threshold),
        }
        if name == "hidden":
            hidden_flag = flag

    report = ["# Final hidden test (run once)", "",
              f"Model: {bundle['name']}. Threshold {threshold:.4f} frozen on validation.",
              "", "| measure | validation | hidden | change |", "|---|---|---|---|"]
    for key, label, pct in [
        ("late_rate", "late rate (all on-time PR-AUC)", True),
        ("pr_auc", "model PR-AUC", False), ("rule_pr_auc", "simple rule PR-AUC", False),
        ("recall", "recall", True), ("precision", "precision", True),
        ("flagged", "orders flagged", True), ("cost", "model cost", False),
        ("cost_all_on_time", "all on-time cost", False),
    ]:
        a, b = results["validation"][key], results["hidden"][key]
        fmt = (lambda v: f"{v:.2%}") if pct else (
            (lambda v: f"{v}") if isinstance(a, int) else (lambda v: f"{v:.4f}"))
        change = f"{(b - a) * 100:+.2f} points" if pct else (
            f"{b - a:+d}" if isinstance(a, int) else f"{b - a:+.4f}")
        report.append(f"| {label} | {fmt(a)} | {fmt(b)} | {change} |")
    for name, r in results.items():
        report.append(f"\nPR-AUC / late rate on {name}: "
                      f"{r['pr_auc'] / r['late_rate']:.2f}x")

    drift = ["# Drift: validation to hidden", "",
             "PSI guide (rule of thumb): below 0.1 small, 0.1-0.25 medium, above 0.25 large.",
             "Month features shift by design because the periods differ.", "",
             "| feature | PSI |", "|---|---|"]
    drift += [f"| {c} | {v:.3f} |" for c, v in drift_table(x_val, x_hid)]

    frame = hid.copy()
    frame["flag"] = hidden_flag
    train_sellers = set(bundle["known"]["main_seller_id"])
    frame["seller_seen_in_train"] = frame["main_seller_id"].isin(train_sellers)
    cuts = np.unique(val["max_distance_km"].dropna().quantile([0, 0.25, 0.5, 0.75, 1]))
    cuts = np.concatenate([[-1], cuts[1:-1], [np.inf]])
    frame["distance_km"] = pd.cut(frame["max_distance_km"], cuts)
    failure = ["# Failure analysis on hidden (groups with 100+ orders)", ""]
    for column in ["customer_state", "purchase_month", "seller_seen_in_train",
                   "distance_km"]:
        failure += group_table(frame, column)

    (REPORTS / "drift.md").write_text("\n".join(drift), encoding="utf-8")
    (REPORTS / "failure_analysis.md").write_text("\n".join(failure), encoding="utf-8")
    FINAL.write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    print("\n" + "\n".join(drift[:14]))
    print("\nSTEP 5 HIDDEN TEST DONE")


if __name__ == "__main__":
    main()