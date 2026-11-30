"""Step 3: baselines, models, cost based threshold, importance, model card."""
import json
from datetime import datetime
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from features import FEATURES, TARGET
from model_utils import CATEGORICAL, NUMERIC, prepare_x

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"

# Business assumption: a missed late order costs 5x a false alarm
COST_MISSED_LATE = 5
COST_FALSE_ALARM = 1
SEED = 42


def logistic():
    numeric = Pipeline([("impute", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler())])
    prep = ColumnTransformer([
        ("num", numeric, NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist",
                              min_frequency=20), CATEGORICAL),
    ])
    return Pipeline([("prep", prep), ("clf", LogisticRegression(max_iter=3000))])


def boosting(params):
    encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1,
                             min_frequency=20, max_categories=250)
    prep = ColumnTransformer([("cat", encoder, CATEGORICAL),
                              ("num", "passthrough", NUMERIC)])
    clf = HistGradientBoostingClassifier(
        categorical_features=list(range(len(CATEGORICAL))),
        early_stopping=False, random_state=SEED, **params)
    return Pipeline([("prep", prep), ("clf", clf)])


def rule_score(x):
    """Simple rule: long distance with few promised days means higher risk."""
    distance = x["max_distance_km"].fillna(0)
    return (distance / x["estimated_days"].clip(lower=1)).to_numpy()


def cost_table(y, score):
    cuts = np.unique(np.quantile(score, np.linspace(0, 1, 401)))
    cuts = np.append(cuts, score.max() + 1)  # option: flag nothing
    rows = []
    for cut in cuts:
        flag = score >= cut
        tp = int((flag & (y == 1)).sum())
        fp = int((flag & (y == 0)).sum())
        fn = int((~flag & (y == 1)).sum())
        rows.append({
            "threshold": float(cut),
            "recall": tp / max(tp + fn, 1),
            "precision": tp / max(tp + fp, 1),
            "flagged": float(flag.mean()),
            "cost": fn * COST_MISSED_LATE + fp * COST_FALSE_ALARM,
        })
    return pd.DataFrame(rows)


def evaluate(name, y, score, never_flag=False):
    table = cost_table(y, score)
    # last row flags nothing (baseline A); otherwise take the lowest cost
    row = len(table) - 1 if never_flag else table["cost"].idxmin()
    best = table.loc[row].to_dict()
    result = {"model": name, "pr_auc": average_precision_score(y, score), **best}
    return result, table


def main():
    REPORTS.mkdir(exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    train = pd.read_csv(DATA / "train.csv")
    val = pd.read_csv(DATA / "validation.csv")  # hidden.csv is never read here
    x_train, y_train = prepare_x(train), train[TARGET].to_numpy()
    x_val, y_val = prepare_x(val), val[TARGET].to_numpy()

    results, tables, models = [], {}, {}

    def record(name, score, params="", never_flag=False):
        result, table = evaluate(name, y_val, score, never_flag)
        result["params"] = params
        results.append(result)
        tables[name] = table
        print(f"{name}: PR-AUC {result['pr_auc']:.4f}")

    record("A: all on-time", np.zeros(len(y_val)), never_flag=True)
    record("B: simple rule", rule_score(x_val))

    print("Training logistic regression...")
    models["C: logistic regression"] = logistic().fit(x_train, y_train)
    record("C: logistic regression",
           models["C: logistic regression"].predict_proba(x_val)[:, 1], "max_iter=3000")

    print("Training gradient boosting...")
    grid = [
        {"learning_rate": 0.05, "max_iter": 200, "max_leaf_nodes": 15},
        {"learning_rate": 0.05, "max_iter": 200, "max_leaf_nodes": 31},
        {"learning_rate": 0.02, "max_iter": 300, "max_leaf_nodes": 15},
        {"learning_rate": 0.1, "max_iter": 100, "max_leaf_nodes": 15},
    ]
    tried = []
    for params in grid:
        model = boosting(params).fit(x_train, y_train)
        score = model.predict_proba(x_val)[:, 1]
        tried.append((average_precision_score(y_val, score), params, model, score))
        print(f"  {params} -> {tried[-1][0]:.4f}")
    _, params, model, score = max(tried, key=lambda item: item[0])
    models["D: gradient boosting"] = model
    record("D: gradient boosting", score, json.dumps(params))

    final = max((r for r in results if r["model"] in models),
                key=lambda r: r["pr_auc"])
    name, threshold = final["model"], final["threshold"]
    model = models[name]
    print(f"\nChosen model: {name}, threshold {threshold:.4f}")

    # Comparison table
    comparison = pd.DataFrame(results)
    lines = ["# Validation comparison", "",
             f"Cost: missed late = {COST_MISSED_LATE}, false alarm = {COST_FALSE_ALARM}",
             f"Late rate in validation: {y_val.mean():.2%}", "",
             "| model | PR-AUC | recall | precision | flagged | cost |",
             "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['model']} | {r['pr_auc']:.4f} | {r['recall']:.2%} | "
                     f"{r['precision']:.2%} | {r['flagged']:.2%} | {int(r['cost'])} |")
    (REPORTS / "model_comparison.md").write_text("\n".join(lines), encoding="utf-8")

    # Threshold vs cost chart
    table = tables[name]
    table = table[table["threshold"] <= 1]
    plt.figure(figsize=(8, 5))
    plt.plot(table["threshold"], table["cost"])
    plt.axvline(threshold, linestyle="--", color="red", label="chosen threshold")
    plt.xlabel("threshold")
    plt.ylabel("total cost on validation")
    plt.title(name)
    plt.legend()
    plt.tight_layout()
    plt.savefig(REPORTS / "threshold_cost.png", dpi=150)
    plt.close()

    # Permutation importance
    print("Measuring feature importance (takes a few minutes)...")
    imp = permutation_importance(model, x_val, y_val, scoring="average_precision",
                                 n_repeats=5, random_state=SEED)
    importance = pd.DataFrame({"feature": FEATURES,
                               "importance": imp.importances_mean,
                               "std": imp.importances_std})
    importance = importance.sort_values("importance", ascending=False)
    importance.to_csv(REPORTS / "feature_importance.csv", index=False)

    # Model file for the API
    typical = {c: float(x_train[c].median()) for c in NUMERIC}
    typical.update({c: x_train[c].mode()[0] for c in CATEGORICAL})
    bundle = {
        "model": model, "name": name, "threshold": threshold, "typical": typical,
        "ranges": {c: (float(x_train[c].min()), float(x_train[c].max()))
                   for c in NUMERIC},
        "known": {c: sorted(x_train[c].astype(str).unique()) for c in CATEGORICAL},
    }
    joblib.dump(bundle, MODELS / "model.joblib")

    # Model card
    top = "\n".join(f"- {r.feature}: {r.importance:.4f}"
                    for r in importance.head(8).itertuples())
    card = f"""# Model card: DelayLens

## Use
Estimates at order time the risk that an order arrives after the estimated date.
It supports follow-up decisions. It must not be used to punish sellers automatically.

## Model
{name}. Parameters: {final['params']}

## Data
Olist Brazilian E-Commerce (CC BY-NC-SA 4.0). Delivered orders only.
Train: {len(train)} orders, late {y_train.mean():.2%}.
Validation: {len(val)} orders, late {y_val.mean():.2%}.

## Validation result
PR-AUC {final['pr_auc']:.4f}, recall {final['recall']:.2%}, precision {final['precision']:.2%}.
Threshold {threshold:.4f}, chosen with cost {COST_MISSED_LATE}:{COST_FALSE_ALARM} (an assumption).
Model, parameters and threshold were chosen on validation, so these numbers are optimistic.

## Top features (permutation importance)
{top}

## Limits
- Old data from one country, so it may not generalize.
- Only delivered orders: canceled or lost orders are not covered.
- Importance and per-order reasons show model behaviour, not causes.
- Probabilities were not separately calibrated.
"""
    (REPORTS / "model_card.md").write_text(card, encoding="utf-8")

    # Run log
    log = comparison[["model", "params", "pr_auc", "recall", "precision",
                      "threshold", "cost"]].copy()
    log.insert(0, "time", datetime.now().isoformat(timespec="seconds"))
    path = REPORTS / "runs.csv"
    log.to_csv(path, mode="a", header=not path.exists(), index=False)

    print("\n" + "\n".join(lines[4:]))
    print("\nSTEP 3 TRAINING DONE")


if __name__ == "__main__":
    main()