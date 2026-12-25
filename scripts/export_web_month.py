"""Write one simulated month to web/month.json, so the website can replay it under two rules.

100 newly listed pets, the same donors, two rules. Out of 200 random months we pick the one closest to
the average result, so the replay is typical rather than flattering. Only simulated amounts and days are
saved: no pet details, IDs or photos.
"""

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.donors import GIFT_SIZES, gift_shape
from everypaw.simulator import POLICIES, Settings, make_month, run_month

RULES = {"none": "No fund", "ours": "No seconds until everyone has eaten"}


def main() -> None:
    sizes = pd.read_csv(GIFT_SIZES)
    gifts = gift_shape(sizes["usd"], sizes["gifts"])
    predictions = ROOT / "models" / "wait_predictions.csv"
    if not predictions.exists():
        raise SystemExit(f"{predictions} is missing. Run: python scripts/train_wait_model.py")
    waits = pd.read_csv(predictions)
    out = {"basic": Settings().basic, "levels": {}}
    for donors in (10, 35, 90):
        s = replace(Settings(), pets=100, donors_per_100=donors)
        months = [make_month(s, *gifts, waits, np.random.default_rng([donors, i])) for i in range(200)]
        care = np.array([[run_month(s, POLICIES[r], m)["basic_care"] for r in RULES.values()] for m in months])
        count = np.array([len(m["gift"]) for m in months])
        off = np.abs(care - care.mean(axis=0)).sum(axis=1) + np.abs(count - donors) / donors
        m = months[int(off.argmin())]
        level = {
            "average": {k: round(float(a), 3) for k, a in zip(RULES, care.mean(axis=0))},
            "need": [round(float(n), 2) for n in m["need"]],
            "homeDay": [None if w else round(float(d), 1) for d, w in zip(m["leaves_on"], m["still_waiting"])],
        }
        for key, rule in RULES.items():
            trace = []
            run_month(s, POLICIES[rule], m, trace)
            level[key] = [[round(float(day), 1), int(pet), round(float(to_pet), 2), round(float(to_fund), 2)] for day, pet, to_pet, to_fund in trace]
        out["levels"][donors] = level
        print(donors, "donors:", level["average"], "this month:", care[int(off.argmin())].round(3), "gifts:", len(m["gift"]))
    path = ROOT / "web" / "month.json"
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {path} ({path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
