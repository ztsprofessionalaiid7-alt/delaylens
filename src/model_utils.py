"""Shared helpers for training, explanation and later the API."""
import numpy as np
import pandas as pd

from features import FEATURES

CATEGORICAL = ["main_seller_id", "main_seller_state", "customer_state",
               "main_category", "payment_type"]
NUMERIC = [f for f in FEATURES if f not in CATEGORICAL]


def prepare_x(df):
    x = df[FEATURES].copy()
    for col in CATEGORICAL:
        x[col] = x[col].astype(object).where(x[col].notna(), "missing")
    for col in NUMERIC:
        x[col] = pd.to_numeric(x[col]).astype(float)
    return x


def explain(bundle, row, top=5):
    """Change in risk when one value is replaced by a typical train value."""
    x = prepare_x(row)
    variants = pd.concat([x] * (len(FEATURES) + 1), ignore_index=True)
    for i, col in enumerate(FEATURES, start=1):
        variants.loc[i, col] = bundle["typical"][col]
    prob = bundle["model"].predict_proba(variants)[:, 1]
    effects = prob[0] - prob[1:]
    order = np.argsort(-np.abs(effects))[:top]
    reasons = [
        {"feature": FEATURES[i], "value": str(x.iloc[0][FEATURES[i]]),
         "effect": round(float(effects[i]), 4)}
        for i in order
    ]
    return float(prob[0]), reasons