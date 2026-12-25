import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from everypaw.donors import gift_shape, make_donors, top_share
from everypaw.simulator import POLICIES, Settings, compare, make_month, pay_fund, run_month

GIFTS, PROB = np.array([0.2, 0.5, 1.0, 2.0, 12.0]), np.full(5, 0.2)


class Donors(unittest.TestCase):
    def test_top_share(self):
        self.assertAlmostEqual(top_share([1] * 10, 0.1), 0.1)
        self.assertAlmostEqual(top_share([91] + [1] * 9, 0.1), 0.91)

    def test_gift_shape_is_relative_to_the_typical_gift(self):
        size, chance = gift_shape([5, 10, 10, 40])
        self.assertEqual(dict(zip(size, chance)), {0.5: 0.25, 1.0: 0.5, 4.0: 0.25})

    def test_made_up_donors_keep_the_pattern_and_hide_rare_people(self):
        rng = np.random.default_rng(0)
        gifts = rng.integers(1, 6, 4000)
        real = pd.DataFrame({"gifts": gifts, "usual_usd": 30.0 - 5 * gifts + 5 * rng.integers(0, 2, 4000)})
        real.loc[0, "usual_usd"] = 5000.0
        made = make_donors(real, 4000)
        self.assertLess(made["usual_usd"].max(), 5000)
        self.assertTrue(set(made["usual_usd"]) <= set(real["usual_usd"]))
        link = lambda d: d["gifts"].corr(d["usual_usd"], method="spearman")
        self.assertAlmostEqual(link(made), link(real), delta=0.05)


OURS = "No seconds until everyone has eaten"


def fake_waits(n=600, seed=0):
    rng = np.random.default_rng(seed)
    speed = rng.choice(5, n, p=[0.03, 0.21, 0.27, 0.22, 0.27])
    guess = np.clip(speed / 5 + rng.normal(0, 0.2, n), 0, 1)
    return pd.DataFrame({"speed": speed, "rule": rng.random(n), "model": guess, "rule_photos_deleted": 0.9})


class Simulator(unittest.TestCase):
    def setUp(self):
        self.s = Settings(pets=60, donors_per_100=60)
        self.waits = fake_waits()
        self.months = [self.month(self.s, i) for i in range(12)]

    def month(self, s, seed):
        return make_month(s, GIFTS, PROB, self.waits, np.random.default_rng(seed))

    def test_no_money_is_created_or_lost(self):
        for change in ({}, dict(leave=0.4), dict(keep=0.5), dict(donors_per_100=400), dict(page_pull=0.5)):
            s = replace(self.s, **change)
            for seed in range(4):
                month = self.month(s, seed)
                for name, policy in POLICIES.items():
                    r = run_month(s, policy, month)
                    self.assertAlmostEqual(r["given"] + r["left"], r["raised"], places=6, msg=f"{name} {change}")

    def test_every_rule_raises_the_same_when_nobody_leaves(self):
        for month in self.months:
            raised = {n: run_month(self.s, p, month)["raised"] for n, p in POLICIES.items()}
            self.assertEqual(len({round(x, 6) for x in raised.values()}), 1, raised)

    def test_donors_who_leave_cost_money(self):
        total = lambda x: sum(run_month(replace(self.s, leave=x), POLICIES["Donors can't choose"], m)["raised"] for m in self.months)
        self.assertGreater(total(0.0), total(0.5))
        self.assertEqual(total(1.0), 0)

    def test_nobody_gets_seconds_until_everyone_has_eaten(self):
        s = replace(self.s, donors_per_100=25)
        for seed in range(6):
            month = self.month(s, seed)
            before_fund = run_month(s, POLICIES[OURS], {**month, "still_waiting": np.zeros(s.pets, bool)})
            most = s.basic * month["need"].sum()
            self.assertLessEqual(before_fund["given"], most + 1e-9)

    def test_fund_pays_highest_priority_first_and_only_pets_still_waiting(self):
        need, got = np.full(4, 100.0), np.array([0.0, 0.0, 0.0, 25.0])
        waiting = np.array([True, True, False, True])
        paid, left = pay_fund(30, got, need, [0.2, 0.9, 1.0, 0.5], waiting, 0.25)
        np.testing.assert_allclose(paid, [5, 25, 0, 0])
        self.assertEqual(left, 0)

    def test_fund_shares_the_rest_by_need_and_keeps_what_nobody_needs(self):
        paid, left = pay_fund(1000, np.zeros(2), np.array([100.0, 300.0]), [1, 0], np.array([True, True]), 0.25)
        np.testing.assert_allclose(paid, [100, 300])
        self.assertAlmostEqual(left, 600)

    def test_deleting_photos_moves_the_simple_rule(self):
        honest, cheated = (self.month(replace(self.s, queue="rule", cheats=c), 0)["priority"] for c in (0.0, 1.0))
        self.assertFalse(np.array_equal(honest, cheated))

    def test_a_fixed_favourite_matters_only_when_donors_leave(self):
        ours = POLICIES["No seconds until everyone has eaten"]
        raised = lambda **change: sum(run_month(s := replace(self.s, **change), ours, self.month(s, i))["raised"] for i in range(5))
        self.assertEqual(raised(fixed_favourite=True), raised())
        self.assertLess(raised(fixed_favourite=True, leave=1.0), raised(leave=1.0))

    def test_results_repeat_with_same_seed(self):
        a, b = (compare(self.s, POLICIES, GIFTS, PROB, self.waits, months=3, seed=1) for _ in range(2))
        for name in POLICIES:
            np.testing.assert_array_equal(a[name]["basic_care"], b[name]["basic_care"])


if __name__ == "__main__":
    unittest.main()
