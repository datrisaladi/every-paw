"""The replay on the website must end with the same counts as the simulator."""

import json
import shutil
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from everypaw.pets import fake_listings
from everypaw.simulator import DAYS, POLICIES, Settings, make_month, run_month
from tests.test_web_fund import run_js

RULES = {"none": "No fund", "ours": "No seconds until everyone has eaten"}
MONTHS = ROOT / "web" / "month.json"
BODY = """
done(data.levels.map((level) => Object.fromEntries(["none", "ours"].map((rule) => {
  const at = (ms) => { const { waiting, full, fund, pets } = M.monthAt(level, data.basic, rule, M.momentAt(ms)); return { waiting, full, fund, got: pets.reduce((t, p) => t + p.got, 0) }; };
  return [rule, { start: at(0), beforeMonthEnd: at(6200), end: at(M.LENGTH) }];
}))));"""


def as_level(m: dict, traces: dict) -> dict:
    """The same format and rounding as scripts/export_web_month.py."""
    level = {
        "need": [round(float(n), 2) for n in m["need"]],
        "homeDay": [None if w else round(float(d), 1) for d, w in zip(m["leaves_on"], m["still_waiting"])],
    }
    for key, trace in traces.items():
        level[key] = [[round(float(day), 1), int(pet), round(float(a), 2), round(float(b), 2)] for day, pet, a, b in trace]
    return level


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class WebReplay(unittest.TestCase):
    def test_final_counts_match_the_simulator_on_random_months(self):
        listings = fake_listings(400, seed=2).assign(speed=lambda x: x["AdoptionSpeed"], rule=0.5, rule_photos_deleted=0.5)
        listings["model"] = np.random.default_rng(3).random(len(listings))
        levels, expected = [], []
        for seed in range(150):
            s = Settings(pets=100, donors_per_100=[10, 35, 90][seed % 3])
            m = make_month(s, np.array([0.3, 1.0, 2.0, 5.0]), np.array([0.3, 0.4, 0.2, 0.1]), listings, np.random.default_rng(seed))
            traces = {key: [] for key in RULES}
            care = {key: run_month(s, POLICIES[rule], m, traces[key])["basic_care"] for key, rule in RULES.items()}
            waiting = int(m["still_waiting"].sum())
            levels.append(as_level(m, traces))
            expected.append((waiting, {key: round(share * waiting) for key, share in care.items()}))
        for (waiting, full), js in zip(expected, run_js("replay.js", BODY, {"basic": 0.25, "levels": levels})):
            for key in RULES:
                self.assertEqual((js[key]["end"]["waiting"], js[key]["end"]["full"]), (waiting, full[key]))

    def test_the_month_on_the_website(self):
        months = json.loads(MONTHS.read_text(encoding="utf-8"))
        levels = list(months["levels"].values())
        self.assertEqual(list(months["levels"]), ["10", "35", "90"])
        for level, js in zip(levels, run_js("replay.js", BODY, {"basic": months["basic"], "levels": levels})):
            stays = np.array([day is None for day in level["homeDay"]])
            for key in RULES:
                got, gifts = np.zeros(len(stays)), np.zeros(len(stays))
                for _, pet, to_pet, _ in level[key]:
                    got[pet] += to_pet
                    gifts[pet] += 1
                full = got >= months["basic"] * np.array(level["need"]) - 0.002 - 0.005 * gifts  # amounts are rounded
                self.assertEqual((js[key]["end"]["waiting"], js[key]["end"]["full"]), (int(stays.sum()), int(full[stays].sum())))
                self.assertEqual(js[key]["start"]["got"], 0)
                self.assertAlmostEqual(js[key]["end"]["got"] / 100, got.sum(), delta=0.01)
            in_fund = sum(row[3] for row in level["ours"] if row[3] > 0)
            self.assertAlmostEqual(js["ours"]["beforeMonthEnd"]["fund"] / 100, in_fund, delta=0.01)  # nothing paid before month end
            self.assertEqual(js["none"]["end"]["fund"], 0)
            self.assertTrue(all(row[0] == DAYS for row in level["ours"] if row[3] < 0))


if __name__ == "__main__":
    unittest.main()
