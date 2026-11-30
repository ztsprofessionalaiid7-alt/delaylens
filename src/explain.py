"""Step 3 check: show reasons for the riskiest validation order."""
from pathlib import Path

import joblib
import pandas as pd

from model_utils import explain, prepare_x

ROOT = Path(__file__).resolve().parents[1]


def main():
    bundle = joblib.load(ROOT / "models" / "model.joblib")
    val = pd.read_csv(ROOT / "data" / "processed" / "validation.csv")
    risk = bundle["model"].predict_proba(prepare_x(val))[:, 1]
    row = val.iloc[[int(risk.argmax())]]
    prob, reasons = explain(bundle, row)
    print(f"Model: {bundle['name']}")
    print(f"Risk: {prob:.2%} (threshold {bundle['threshold']:.2%})")
    print("Late flag:", prob >= bundle["threshold"])
    print("Main reasons (+ raises risk, - lowers risk):")
    for r in reasons:
        print(f"  {r['feature']} = {r['value']}: {r['effect']:+.4f}")


if __name__ == "__main__":
    main()