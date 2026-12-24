import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from everypaw.donors import top_share, weighted_quantile
from everypaw.simulator import POLICIES, Policy, Settings, compare, make_month, run_month

GIFTS, PROB = np.array([0.2, 0.5, 1.0, 2.0, 12.0]), np.full(5, 0.2)


class DonorMaths(unittest.TestCase):
    def test_equal_weights_match_plain_median(self):
        self.assertAlmostEqual(weighted_quantile([5, 1, 3], [1, 1, 1], 0.5), 3)

    def test_heavier_person_pulls_the_median(self):
        self.assertGreater(weighted_quantile([1, 2, 10], [1, 1, 8], 0.5), 5)

    def test_top_share(self):
        self.assertAlmostEqual(top_share([1] * 10, [1] * 10, 0.1), 0.1)
        self.assertAlmostEqual(top_share([91] + [1] * 9, [1] * 10, 0.1), 0.91)


class Simulator(unittest.TestCase):
    def setUp(self):
        self.s = Settings(pets=60, visitors=70)
        self.months = [make_month(self.s, GIFTS, PROB, np.random.default_rng(i)) for i in range(15)]

    def test_no_money_is_created_or_lost(self):
        policies = {**POLICIES, "forecast": Policy(order="wait", overflow=True, share=0.2, payout="forecast")}
        for month in self.months:
            for name, policy in policies.items():
                r = run_month(self.s, policy, month)
                self.assertAlmostEqual(r["given"], r["raised"], places=6, msg=name)

    def test_same_order_means_same_first_choice_and_total(self):
        """A fund with nobody put off cannot raise more or less than the first donor gives."""
        s = replace(self.s, visitors=1, base_give=1.0, page_pull=0.0)
        month = make_month(s, GIFTS, PROB, np.random.default_rng(3))
        totals = {n: run_month(s, p, month)["raised"] for n, p in POLICIES.items()}
        self.assertEqual(len({round(t, 9) for t in totals.values()}), 1)

    def test_everyone_put_off_raises_nothing(self):
        r = run_month(self.s, POLICIES["Popular first + fund + 10%"], self.months[0], put_off=1.0)
        self.assertEqual(r["raised"], 0)

    def test_overflow_fund_never_pays_beyond_need_while_needs_remain(self):
        for month in self.months:
            r = run_month(self.s, POLICIES["Longest wait first + fund"], month)
            if r["need_met"] < 0.999:
                self.assertAlmostEqual(r["beyond_need"], 0, places=9)

    def test_results_repeat_with_same_seed(self):
        a = compare(self.s, POLICIES, GIFTS, PROB, months=3, seed=1)
        b = compare(self.s, POLICIES, GIFTS, PROB, months=3, seed=1)
        for name in POLICIES:
            np.testing.assert_array_equal(a[name]["basic_care"], b[name]["basic_care"])


if __name__ == "__main__":
    unittest.main()
