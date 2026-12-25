"""The website's money rules (JavaScript) must match the ones tested in the simulator (Python)."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.pets import fake_listings
from everypaw.simulator import DAYS, POLICIES, Settings, make_month, pay_fund, run_month

OURS = POLICIES["No seconds until everyone has eaten"]


def run_js(module: str, body: str, data=None):
    """Run `body` in Node with one web module as M and the test data as `data`. It must call done(result)."""
    code = f"""
    import fs from "node:fs";
    const load = (name) => import(new URL(name, {json.dumps((ROOT / "web").as_uri() + "/")}));
    const M = await load({json.dumps(module)});
    const data = JSON.parse(fs.readFileSync(0, "utf8"));
    const done = (result) => console.log(JSON.stringify(result));
    {body}"""
    result = subprocess.run(["node", "--input-type=module", "-e", code], input=json.dumps(data), capture_output=True, text=True, timeout=50)
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def random_pets(rng, n: int) -> dict:
    """Needs are whole multiples of 4 sen, so one bowl (a quarter) is a whole number of sen in both languages."""
    need = 4 * rng.integers(750, 5000, n)
    return {
        "need": need,
        "got": np.floor(need * rng.choice([0, 0, 0.1, 0.25, 0.6, 1.0], n)).astype(int),
        "wait": rng.random(n),
        "days": rng.integers(0, 200, n),
        "home": rng.random(n) < 0.25,
    }


def as_state(p: dict, fund: int = 0) -> dict:
    pets = [
        dict(id=i, need=int(p["need"][i]), got=int(p["got"][i]), wait=float(p["wait"][i]), daysListed=int(p["days"][i]), home=bool(p["home"][i]))
        for i in range(len(p["need"]))
    ]
    return {"fund": fund, "pets": pets, "gifts": []}


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class WebFund(unittest.TestCase):
    def test_month_end_matches_the_simulator(self):
        rng, cases, expected = np.random.default_rng(5), [], []
        for case in range(120):
            p = random_pets(rng, int(rng.integers(3, 25)))
            room = int((p["need"] - p["got"])[~p["home"]].sum())
            fund = int(room * rng.uniform(0.02, 0.9)) if case % 4 else room + int(rng.integers(0, 5000))  # every fourth has leftovers
            priority = np.where(p["days"] > 100, p["days"], p["wait"])  # over 100 days goes first, longest first
            cases.append(as_state(p, fund))
            expected.append(pay_fund(fund, p["got"].astype(float), p["need"].astype(float), priority, ~p["home"], 0.25))
        body = "done(data.map((s) => { const rows = M.payFund(s); return { rows, left: s.fund, got: s.pets.map((p) => p.got) }; }));"
        for case, js, (paid, left) in zip(cases, run_js("fund.js", body, cases), expected):
            before = np.array([p["got"] for p in case["pets"]])
            js_paid = np.array(js["got"]) - before
            self.assertEqual(js_paid.sum() + js["left"], case["fund"])  # exact to the sen
            self.assertEqual({r["id"]: r["bowl"] + r["extra"] for r in js["rows"]}, {p["id"]: d for p, d in zip(case["pets"], js_paid) if not p["home"]})
            np.testing.assert_allclose(js_paid, paid, atol=1.001)  # sharing by need is rounded to whole sen
            self.assertAlmostEqual(js["left"], left, delta=0.001)

    def test_a_whole_month_of_gifts_matches_the_simulator(self):
        listings = fake_listings(400, seed=2).assign(speed=lambda x: x["AdoptionSpeed"], rule=0.5, rule_photos_deleted=0.5)
        listings["model"] = np.random.default_rng(3).random(len(listings))
        months, traces = [], []
        for seed in range(12):
            s = Settings(pets=60, donors_per_100=[20, 60, 200][seed % 3], keep=0.3)
            m = make_month(s, np.array([0.3, 1.0, 2.0, 5.0]), np.array([0.3, 0.4, 0.2, 0.1]), listings, np.random.default_rng(seed))
            m["need"] = np.round(m["need"] * 25) / 25  # whole multiples of 4 sen
            m["gift"] = np.round(m["gift"], 2)
            trace = []
            run_month(s, OURS, m, trace)
            keep = dict(zip(m["day"], m["u_keep"] < s.keep))
            gifts = [[float(day), pet, round((kept + rest) * 100), bool(keep[day])] for day, pet, kept, rest in trace if day < DAYS]
            pets = [
                dict(id=i, need=round(m["need"][i] * 100), got=0, wait=float(m["priority"][i]), daysListed=0, leaves=float(m["leaves_on"][i]))
                for i in range(s.pets)
            ]
            months.append({"gifts": gifts, "pets": pets, "stays": m["still_waiting"].tolist()})
            traces.append(trace)
        body = """
        done(data.map(({ gifts, pets, stays }) => {
          const state = { fund: 0, pets, gifts: [] };
          const splits = gifts.map(([day, id, amount, keep]) => {
            for (const pet of pets) pet.home = pet.leaves <= day;
            const { toPet, toFund } = M.give(state, id, amount, keep);
            return [id, toPet, toFund];
          });
          pets.forEach((pet, i) => (pet.home = !stays[i]));
          const rows = M.payFund(state);
          return { splits, paid: Object.fromEntries(rows.map((r) => [r.id, r.bowl + r.extra])) };
        }));"""
        for js, trace in zip(run_js("fund.js", body, months), traces):
            gifts = [[pet, round(kept * 100), round(rest * 100)] for day, pet, kept, rest in trace if day < DAYS]
            self.assertEqual(js["splits"], gifts)
            paid = {pet: amount * 100 for day, pet, amount, _ in trace if day == DAYS}
            for pet, amount in js["paid"].items():
                self.assertAlmostEqual(amount, paid.get(int(pet), 0), delta=1.001)

    def test_gifts_never_lose_or_create_money(self):
        rng = np.random.default_rng(6)
        cases = []
        for _ in range(40):
            p = random_pets(rng, 6)
            gifts = [[int(rng.integers(0, 6)), int(rng.integers(1, 30000)), bool(rng.integers(0, 2))] for _ in range(60)]
            cases.append({"state": as_state(p), "gifts": gifts})
        body = """
        const money = (s) => s.fund + s.pets.reduce((total, p) => total + p.got, 0);
        const wrong = [];
        let given = 0, refused = 0;
        for (const { state, gifts } of data) {
          for (const [id, amount, keep] of gifts) {
            const pet = state.pets[id], before = money(state), had = pet.got, anyHungry = state.pets.some(M.isHungry);
            try { M.give(state, id, amount, keep); } catch {
              refused++;
              if (money(state) !== before) wrong.push("a refused gift moved money");
              if (M.isHungry(pet)) wrong.push("a hungry pet was refused");
              continue;
            }
            given++;
            if (money(state) !== before + amount) wrong.push("money lost or created");
            if (pet.got > pet.need) wrong.push("more than a month");
            if (pet.home) wrong.push("gave to a pet that went home");
            if (anyHungry && had >= M.bowlOf(pet)) wrong.push("picked a fed pet while others were hungry");
            if (anyHungry && !keep && pet.got > M.bowlOf(pet)) wrong.push("seconds while others were hungry");
          }
          const before = money(state);
          M.payFund(state);
          if (money(state) !== before) wrong.push("month end changed the total");
        }
        done({ wrong, given, refused });"""
        r = run_js("fund.js", body, cases)
        self.assertEqual(r["wrong"], [])
        self.assertGreater(r["given"], 200)
        self.assertGreater(r["refused"], 200)

    def test_bad_amounts_are_refused(self):
        body = """
        const state = { fund: 0, gifts: [], pets: [{ id: 0, need: 10000, got: 0, wait: 0.5, daysListed: 0 }] };
        let refused = 0;
        for (const bad of [0, -5, 1.5, NaN, "30"]) { try { M.give(state, 0, bad); } catch { refused++; } }
        done({ refused, read: data.map(M.readMoney) });"""
        good = ["30", " RM 12.50 ", "1,000", "1,000.50", "0.01", "10000", "10,000"]
        bad = ["", "0", "-5", "1.234", "ten", "10000.01", "1e3", "12,50", "1,5", "1,00", "1,,,2", "1000,000", ",500"]
        r = run_js("fund.js", body, good + bad)
        self.assertEqual(r["refused"], 5)
        self.assertEqual(r["read"], [3000, 1250, 100000, 100050, 1, 1000000, 1000000] + [None] * len(bad))

    def test_next_month_keeps_only_the_leftover_fund(self):
        p = {"need": [4000, 8000], "got": [4000, 100], "wait": [0.1, 0.2], "days": [90, 5], "home": [False, True]}
        r = run_js("fund.js", "done(M.nextMonth(data));", as_state(p, 77))
        self.assertEqual((r["fund"], r["gifts"], r["report"]), (77, [], None))
        self.assertEqual([(q["id"], q["got"], q["daysListed"]) for q in r["pets"]], [(0, 0, 120)])


if __name__ == "__main__":
    unittest.main()
