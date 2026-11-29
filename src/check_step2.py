"""Step 2c: check the split, the leakage list and the case files."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from features import FEATURES, FORBIDDEN, NOT_FEATURES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
EXPECTED = {  # tag: (dev, hidden)
    "data": (5, 3), "leakage": (3, 1), "valid_input": (4, 2),
    "bad_input": (3, 2), "unseen": (3, 1), "extreme": (2, 1),
}


def main():
    info = json.loads((ROOT / "reports" / "split_info.json").read_text("utf-8"))
    frames = {}
    for name in ["train", "validation", "hidden"]:
        path = OUT / f"{name}.csv"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == info[name]["sha256"], \
            f"{name}.csv changed"
        frames[name] = pd.read_csv(path, parse_dates=["order_purchase_timestamp"])
    col = "order_purchase_timestamp"
    assert frames["train"][col].max() < frames["validation"][col].min(), "time overlap"
    assert frames["validation"][col].max() < frames["hidden"][col].min(), "time overlap"
    ids = pd.concat([f["order_id"] for f in frames.values()])
    assert ids.is_unique, "same order in two splits"
    print("OK split")

    banned = set(FORBIDDEN) | set(NOT_FEATURES)
    assert not banned & set(FEATURES), f"leakage: {banned & set(FEATURES)}"
    assert set(FEATURES) <= set(frames["train"].columns), "feature missing in data"
    print("OK leakage list")

    cases = []
    for split in ["dev", "hidden"]:
        text = (ROOT / "cases" / f"{split}.jsonl").read_text("utf-8")
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
        assert all(r["split"] == split for r in rows), f"wrong split in {split}"
        cases += rows
    assert len({c["id"] for c in cases}) == len(cases) == 30, "need 30 unique ids"
    counts = Counter((c["tag"], c["split"]) for c in cases)
    for tag, (dev, hidden) in EXPECTED.items():
        assert (counts[tag, "dev"], counts[tag, "hidden"]) == (dev, hidden), tag
    print("OK cases: 20 dev + 10 hidden")
    print("STEP 2 CHECK PASSED")


if __name__ == "__main__":
    main()