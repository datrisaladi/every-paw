"""Train the wait-time model and test it once on rescuers it has never seen.

Models are compared by cross-validation on 80% of rescuers. Only the winner is tried on the other
20%. Writes reports/wait_model.md, models/wait_model.joblib and models/wait_predictions.csv (about a
minute). Use --demo to try it on made-up pets (prints the report, saves nothing).
"""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.pets import LONG_WAIT, fake_listings, load_listings, make_features
from everypaw.wait_model import (
    EVERY_DETAIL, RULE, calibration_table, cross_validate, make_models, rescuer_interval, score, score_groups,
    split_rescuers,
)  # fmt: skip

HEAD = "| Model | AUC | Average precision | Brier error | Long-waiting pets found in the top quarter |\n|---|---|---|---|---|"


def row(name: str, s: dict) -> str:
    return f"| {name} | {s['auc']:.3f} | {s['average_precision']:.3f} | {s['brier']:.3f} | {s['found_in_first_quarter']:.0%} |"


def main() -> None:
    demo = "--demo" in sys.argv
    listings = fake_listings(1500) if demo else load_listings()
    X, speed = make_features(listings), listings["AdoptionSpeed"].to_numpy()
    y, rescuers = (speed == LONG_WAIT).astype(int), listings["RescuerID"].to_numpy()
    dev, test = split_rescuers(y, rescuers)

    cv = {}
    for name in make_models():
        p, _ = cross_validate(name, X.iloc[dev], y[dev], rescuers[dev])
        cv[name] = score(y[dev], p, speed[dev])
    winner = max((n for n in cv if n != EVERY_DETAIL), key=lambda n: cv[n]["average_precision"])

    model = make_models()[winner].fit(X.iloc[dev], y[dev])
    p = model.predict_proba(X.iloc[test])[:, 1]
    final = score(y[test], p, speed[test])
    low, high = rescuer_interval(y[test], p, rescuers[test])

    # Ten other splits: two rounds of five groups, each covering every pet once.
    rounds = {n: [cross_validate(n, X, y, rescuers, seed) for seed in (101, 102)] for n in dict.fromkeys([RULE, winner, EVERY_DETAIL])}
    again = {n: pd.DataFrame([score(y[g == k], q[g == k], speed[g == k]) for q, g in r for k in range(5)]) for n, r in rounds.items()}
    waiting = speed >= 3
    after_month = {n: np.mean([roc_auc_score(y[waiting], q[waiting]) for q, _ in r]) for n, r in rounds.items()}

    out = ["# How well can we predict which pets wait longest?", ""]
    out += ["**Made-up pets, for testing the code only.**", ""] if demo else []
    out += [f"A long wait means not adopted within 100 days. That happened to {y.mean():.0%} of {len(y):,} listings from", f"{len(np.unique(rescuers)):,} rescuers.", ""]
    out += ["The model decides which pets the shared fund helps first, so it must be hard to cheat. It ignores details a rescuer", "could change in a minute to look needier: photos, videos, fee, name and description. The rule and the last row below", "do use them, to show what that costs.", ""]
    out += ["## Comparing models (cross-validation, 80% of the data)", "", HEAD] + [row(n, s) for n, s in cv.items()]
    out += ["", f"## Final test: {winner}, on {len(np.unique(rescuers[test])):,} unseen rescuers ({len(test):,} pets)", "", HEAD, row(winner, final)]
    out += ["", f"95% range for AUC: {low:.3f} to {high:.3f}. An AUC of 0.5 is guessing and 1.0 is perfect. Picking pets at random would", f"find 25% of long-waiting pets in the top quarter. Rank correlation with adoption speed: {final['rank_correlation']:.2f}.", ""]
    out += ["## Was that split lucky?", "", "The same test on ten other ways of splitting the rescuers. These averages are the fairest numbers to quote.", ""]
    out += ["| Model | Average AUC | Lowest to highest | Long-waiting pets found in the top quarter | AUC on pets still waiting after a month |", "|---|---|---|---|---|"]
    out += [f"| {n} | {r['auc'].mean():.3f} | {r['auc'].min():.3f} to {r['auc'].max():.3f} | {r['found_in_first_quarter'].mean():.0%} | {after_month[n]:.3f} |" for n, r in again.items()]
    out += ["", "The last column matters most for the fund, which pays at month end. By then the easy cases have gone home, so the", "job is harder.", ""]
    out += ["## Do the percentages mean what they say?", "", "| Pets | Predicted long wait | Actually waited |", "|---|---|---|"]
    out += [f"| {int(r.pets):,} | {r.predicted:.0%} | {r.actual:.0%} |" for r in calibration_table(y[test], p).itertuples()]
    Xt = X.iloc[test]
    age = Xt["age_months"].map(lambda a: "Up to 3 months" if a <= 3 else "4 to 12 months" if a <= 12 else "Over 1 year")
    out += ["", "## Does it work for every kind of pet?", "", "| Group | Pets | AUC | Predicted | Actual |", "|---|---|---|---|---|"]
    for groups in (Xt["type"].map({1: "Dogs", 2: "Cats"}), age):
        for r in score_groups(y[test], p, groups).itertuples():
            out.append(f"| {r.group} | {r.pets:,} | {r.auc:.3f} | {r.predicted:.0%} | {r.actual:.0%} |")
    out += ["", "## Limits", "", "- The records are historical, so the patterns may have changed since.", "- Rescuers type in age and breed, which matter to the model, so someone could still lie about them.", "- The model finds patterns, not causes.", "- We only know that a pet waited more than 100 days, not how much longer.", ""]
    text = "\n".join(out)
    print(text)
    if demo:
        return
    (ROOT / "reports" / "wait_model.md").write_text(text, encoding="utf-8")
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump(model, ROOT / "models" / "wait_model.joblib")
    # For the simulator: predictions from models that never saw the pet's rescuer. No IDs are saved.
    waits = {"speed": speed, "rule": rounds[RULE][0][0], "model": rounds[winner][0][0]}
    # What the rule would say about each pet if its rescuer deleted every photo to look needier.
    waits["rule_photos_deleted"], _ = cross_validate(RULE, X, y, rescuers, 101, X_test=X.assign(photos=0.0))
    pd.DataFrame(waits).round(5).to_csv(ROOT / "models" / "wait_predictions.csv", index=False)


if __name__ == "__main__":
    main()
