"""Payouts to rescuers must add up exactly, and doubtful ones must wait for a check."""

import json
import shutil
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.test_web_fund import run_js


DETAILS = dict(
    type=1, breed=307, is_mixed=1, colour=1, colours=2, gender=1, size=2, fur_length=1,
    vaccinated=1, dewormed=1, sterilized=2, health=1, quantity=1,
)  # fmt: skip


def pet(i, rescuer, got=1000, **details):
    return dict(id=i, name=f"Pet {i}", rescuer=rescuer, got=got, need=10000, age_months=i, state=41326) | DETAILS | details


def payouts(pets, rescuers, fund_rows=()):
    return run_js("payouts.js", "done(M.makePayouts(...data));", [pets, rescuers, list(fund_rows)])


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class WebPayouts(unittest.TestCase):
    def test_one_payout_each_and_an_exact_total(self):
        rng = np.random.default_rng(4)
        rescuers = {str(r): {"name": f"Rescuer {r}"} for r in range(6)}
        cases = []
        for _ in range(50):
            pets = [pet(i, str(rng.integers(0, 6)), int(rng.choice([0, rng.integers(1, 20000)]))) for i in range(20)]
            rows = [dict(id=p["id"], bowl=p["got"] // 3, extra=p["got"] // 7) for p in pets]
            cases.append([pets, rescuers, rows])
        for (pets, _, rows), result in zip(cases, run_js("payouts.js", "done(data.map((c) => M.makePayouts(...c)));", cases)):
            self.assertEqual(sum(r["amount"] for r in result), sum(p["got"] for p in pets))
            self.assertEqual(sum(r["fromFund"] for r in result), sum(r["bowl"] + r["extra"] for r in rows))
            self.assertEqual(len({r["id"] for r in result}), len(result))
            self.assertTrue(all(r["amount"] > 0 for r in result))

    def test_new_rescuers_are_held(self):
        rows = payouts([pet(1, "old"), pet(2, "new")], {"old": {}, "new": {"isNew": True}})
        self.assertEqual({r["id"]: len(r["hold"]) for r in rows}, {"old": 0, "new": 1})

    def test_high_monthly_costs_are_held(self):
        rows = payouts([pet(1, "usual", need=30000), pet(2, "high", need=30001)], {"usual": {}, "high": {}})
        self.assertEqual({r["id"]: len(r["hold"]) for r in rows}, {"usual": 0, "high": 1})

    def test_look_alike_listings_are_held(self):
        rescuers = {"a": {}, "b": {}, "c": {}}
        held = lambda *pets: sorted(r["id"] for r in payouts(list(pets), rescuers) if r["hold"])
        first, other = pet(5, "a"), pet(9, "c")
        self.assertEqual(held(first, pet(6, "b", age_months=5), other), ["a", "b"])  # same details, same area
        self.assertEqual(held(first, pet(6, "b", age_months=5, state=41336), other), [])  # another area, another name
        self.assertEqual(held(first, pet(6, "b", age_months=5, state=41336, name=" pet 5"), other), ["a", "b"])  # another area, same name
        for detail in DETAILS:
            self.assertEqual(held(first, pet(6, "b", age_months=5, **{detail: 3}), other), [], detail)  # one detail differs
        self.assertEqual(held(first, pet(6, "a", age_months=5), other), ["a"])  # one rescuer listing a pet twice

    def test_a_large_share_of_the_fund_is_held(self):
        rescuers = {r: {} for r in "abcd"}
        pets = [pet(i, r, 5000) for i, r in enumerate("abcd")]
        fund = lambda *amounts: [dict(id=i, bowl=a, extra=0) for i, a in enumerate(amounts)]
        held = lambda rows: sorted(r["id"] for r in payouts(pets, rescuers, rows) if r["hold"])
        self.assertEqual(held(fund(30000, 30000, 30000, 10000)), [])  # exactly 30% is fine
        self.assertEqual(held(fund(30001, 29999, 30000, 10000)), ["a"])
        self.assertEqual(held(fund(20000, 0, 0, 0)), [])  # up to RM 200 is never held for its share
        self.assertEqual(held(fund(20001, 0, 0, 0)), ["a"])
        self.assertEqual(held(fund(0, 0, 0, 0)), [])

    def test_the_demo_shows_every_planted_problem(self):
        model = json.loads((ROOT / "web" / "model.json").read_text(encoding="utf-8"))
        body = """
        const { firstMonth, RESCUERS } = await load("pets.js");
        const { payFund } = await load("fund.js");
        const state = firstMonth(data);
        const rows = payFund(state);
        done({ sheet: M.makePayouts(state.pets, RESCUERS, rows), given: state.pets.reduce((t, p) => t + p.got, 0),
               planted: Object.keys(RESCUERS).filter((id) => RESCUERS[id].planted) });"""
        r = run_js("payouts.js", body, model)
        self.assertEqual(sorted(row["id"] for row in r["sheet"] if row["hold"]), sorted(r["planted"]))
        self.assertEqual(len(r["planted"]), 3)
        self.assertEqual(sum(row["amount"] for row in r["sheet"]), r["given"])

    def test_one_ordinary_gift_holds_only_the_planted_rescuers(self):
        model = json.loads((ROOT / "web" / "model.json").read_text(encoding="utf-8"))
        body = """
        const { firstMonth, RESCUERS } = await load("pets.js");
        const { give, payFund, room } = await load("fund.js");
        const start = firstMonth(data);
        const held = [];
        for (const pet of start.pets.filter((p) => room(p, start.pets))) {
          for (const amount of [1000, 3000, 5000, 10000]) {
            const state = structuredClone(start);
            give(state, pet.id, amount);
            const rows = payFund(state);
            held.push(M.makePayouts(state.pets, RESCUERS, rows).filter((row) => row.hold.length).map((row) => row.id).sort().join(""));
          }
        }
        done(held);"""
        held = run_js("payouts.js", body, model)
        self.assertEqual(len(held), 24)  # 6 pets can be picked, 4 gift buttons
        self.assertEqual(set(held), {"fgh"})


if __name__ == "__main__":
    unittest.main()
