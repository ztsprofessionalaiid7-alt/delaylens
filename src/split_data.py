"""Step 2a: time based train / validation / hidden split."""
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
INFO = ROOT / "reports" / "split_info.json"

VAL_START = "2018-03-01"
HIDDEN_START = "2018-06-01"


def main():
    if INFO.exists():
        raise SystemExit("Split already exists. Do not split again.")
    df = pd.read_csv(OUT / "orders_clean.csv",
                     parse_dates=["order_purchase_timestamp"])
    when = df["order_purchase_timestamp"]
    parts = {
        "train": df[when < VAL_START],
        "validation": df[(when >= VAL_START) & (when < HIDDEN_START)],
        "hidden": df[when >= HIDDEN_START],
    }
    assert sum(len(p) for p in parts.values()) == len(df), "rows lost"

    info = {"validation_start": VAL_START, "hidden_start": HIDDEN_START}
    for name, part in parts.items():
        assert len(part) > 0, f"{name} is empty"
        path = OUT / f"{name}.csv"
        part.to_csv(path, index=False)
        info[name] = {
            "rows": len(part),
            "from": str(part["order_purchase_timestamp"].min()),
            "to": str(part["order_purchase_timestamp"].max()),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        text = f"{name}: {len(part)} rows ({len(part) / len(df):.1%})"
        if name != "hidden":  # do not look at hidden labels
            text += f", late rate {part['late'].mean():.2%}"
        print(text)
    INFO.write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("Saved: reports/split_info.json")


if __name__ == "__main__":
    main()+S+S