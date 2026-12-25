"""The form, the demo pets and the words on the page must fit the real model and our promises to donors."""

import json
import re
import shutil
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from everypaw.pets import SAFE_NUMERIC, CATEGORICAL, fake_listings, make_features
from tests.test_web_fund import run_js

MODEL = json.loads((WEB / "model.json").read_text(encoding="utf-8"))
FORM = dict(
    name=" Kopi ", type="1", breed="307", mixed=False, years="2", months="3", gender="1", colour="2", colours="1", size="2", fur_length="1",
    vaccinated="3", dewormed="3", sterilized="2", health="1", state="41326", quantity="1", cost="120", days="0",
)  # fmt: skip


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class WebPages(unittest.TestCase):
    def test_every_choice_in_the_form_is_one_the_model_knows(self):
        labels = run_js("labels.js", "done({ ...M });")
        codes = lambda pairs: [str(code) for code, _ in pairs]
        shared = max(MODEL["codes"]["breed"].values())  # the code all rare breeds share
        offered = codes(labels["BREEDS"]["1"]) + codes(labels["BREEDS"]["2"])
        own = {b for b, code in MODEL["codes"]["breed"].items() if code != shared}
        self.assertEqual(set(offered) - {"0"}, own)
        self.assertEqual(MODEL["codes"]["breed"]["0"], shared)  # "Other breed"
        for name, key in [("type", "TYPES"), ("gender", "GENDERS"), ("colour", "COLOURS"), ("health", "HEALTH"), ("vaccinated", "YES_NO")]:
            self.assertEqual(set(codes(labels[key])), set(MODEL["codes"][name]))
        self.assertEqual(set(codes(labels["STATES"])) - set(MODEL["codes"]["state"]), {"41380"})  # Perlis has no past listings

    def test_the_form_builds_the_same_details_as_python(self):
        listings = fake_listings(200, seed=4)
        listings.loc[:20, ["Color2", "Color3"]] = 0
        forms = []
        for _, r in listings.iterrows():
            colours = int((r[["Color1", "Color2", "Color3"]] > 0).sum())
            forms.append(FORM | dict(
                type=str(r.Type), breed=str(r.Breed1), mixed=bool(r.Breed2), years=str(r.Age // 12), months=str(r.Age % 12), gender=str(r.Gender),
                colour=str(r.Color1), colours=str(colours), size=str(r.MaturitySize), fur_length=str(r.FurLength), vaccinated=str(r.Vaccinated),
                dewormed=str(r.Dewormed), sterilized=str(r.Sterilized), health=str(r.Health), state=str(r.State), quantity=str(r.Quantity),
            ))  # fmt: skip
        results = run_js("listing.js", "done(data.map(M.readListing));", forms)
        self.assertEqual([r["wrong"] for r in results], [[]] * len(forms))
        columns = CATEGORICAL + SAFE_NUMERIC
        self.assertEqual(sorted(columns), sorted(MODEL["features"]))
        js = pd.DataFrame([r["pet"] for r in results])[columns].astype(float)
        np.testing.assert_array_equal(js, make_features(listings)[columns].astype(float))

    def test_wrong_details_are_named(self):
        bad = {"name": "  ", "years": "two", "months": "12", "quantity": "0", "cost": "9.99", "days": "-1"}
        for field, text in bad.items():
            result = run_js("listing.js", "done(M.readListing(data));", FORM | {field: text})
            self.assertEqual(result["wrong"], [field])

    def test_what_matters_changes_one_detail_at_a_time(self):
        body = """
        const { predictWait } = await load("model.js");
        const { pet } = M.readListing(data.form);
        const rows = M.whatMatters(data.model, pet);
        const young = predictWait(data.model, { ...pet, age_months: 3 });
        done({ rows, now: predictWait(data.model, pet), young, words: [0.04, 0.41, 0.66].map(M.inTen) });"""
        r = run_js("listing.js", body, {"model": MODEL, "form": FORM})
        moves = [abs(row["now"] - row["then"]) for row in r["rows"]]
        self.assertTrue(1 <= len(moves) <= 3 and moves == sorted(moves, reverse=True))
        self.assertTrue(all(row["now"] == r["now"] for row in r["rows"]))
        self.assertEqual(r["rows"][0]["label"], "Age")
        self.assertEqual(r["rows"][0]["then"], r["young"])
        self.assertEqual(r["words"], ["Fewer than 1 in 10", "About 4 in 10", "About 7 in 10"])

    def test_demo_pets_have_every_detail_and_the_line_is_right(self):
        body = """
        const { inLine } = await load("fund.js");
        const state = M.firstMonth(data);
        done({ pets: state.pets, line: inLine(state.pets), rescuers: Object.keys(M.RESCUERS) });"""
        r = run_js("pets.js", body, MODEL)
        for pet in r["pets"]:
            self.assertTrue(set(MODEL["features"]) <= set(pet))
            self.assertTrue(0 < pet["wait"] < 1 and pet["need"] % 4 == 0 and pet["rescuer"] in r["rescuers"])
        long, rest = [[p for p in r["line"] if (p["daysListed"] > 100) == over] for over in (True, False)]
        self.assertEqual(r["line"], sorted(long, key=lambda p: -p["daysListed"]) + sorted(rest, key=lambda p: -p["wait"]))
        self.assertGreaterEqual(len(long), 2)

    def test_the_split_is_explained_before_giving(self):
        body = """
        const pet = (id, name, got) => ({ id, name, need: 10000, got, wait: 0.5, daysListed: 0 });
        const say = (got, other, amount, keep) => { const p = pet(1, "Milo", got); return M.splitWords({ pets: [p, pet(2, "Duke", other)] }, p, amount, keep); };
        done(data.map((args) => say(...args)));"""
        cases = [[0, 0, 3000, False], [0, 0, 1000, False], [0, 0, 3000, True], [0, 0, 12000, True], [0, 2500, 3000, False], [2500, 2500, 9000, False]]
        self.assertEqual(run_js("gift.js", body, cases), [
            "RM 25 fills Milo's bowl. RM 5 goes to the shared fund, for pets still hungry at month end.",
            "All RM 10 goes to Milo. RM 15 more would fill the bowl.",
            "RM 25 fills Milo's bowl and RM 5 more stays with Milo.",
            "RM 25 fills Milo's bowl and RM 75 more stays with Milo. That covers the whole month, "
            "so the last RM 20 goes to the shared fund, for pets still hungry at month end.",
            "RM 25 fills Milo's bowl. RM 5 goes to the shared fund.",
            "RM 75 covers the rest of Milo's month. RM 15 goes to the shared fund.",
        ])  # fmt: skip

    def test_the_month_end_reason_never_mentions_a_long_wait(self):
        body = 'done(data.map((place) => M.whyThisPet({ name: "Duke" }, { place, bowl: place ? 3000 : 0, extra: 0 })));'
        first, last, shared = run_js("give.js", body, [3, 11, None])
        self.assertEqual(first, "Duke had no full bowl and was third in line.")
        self.assertEqual(last, "Duke had no full bowl and was number 11 in line.")
        self.assertNotRegex(shared, r"wait|days|in line")


class WebFiles(unittest.TestCase):
    def test_no_outside_requests_and_no_typed_html(self):
        page = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'(?:src|href)="(?!#|data:)([^"]+)"', page), ["styles.css", "https://doi.org/10.24432/C5401H", "app.js"])
        self.assertNotIn("url(", (WEB / "styles.css").read_text(encoding="utf-8"))
        for file in WEB.glob("*.js"):
            code = file.read_text(encoding="utf-8")
            self.assertNotRegex(code, r"innerHTML|insertAdjacentHTML|document\.write", file.name)
            self.assertEqual([u for u in re.findall(r"https?://[^\"'\s]+", code) if u != "http://www.w3.org/2000/svg"], [], file.name)

    def test_donors_never_see_a_predicted_wait(self):
        for name in ("give.js", "gift.js", "card.js"):
            self.assertNotRegex((WEB / name).read_text(encoding="utf-8"), r"\.wait\b|daysListed|likely to wait", name)

    def test_every_element_the_code_looks_up_exists(self):
        page = (WEB / "index.html").read_text(encoding="utf-8")
        ids = set(re.findall(r'\bid="([^"]+)"', page)) | {"report-title"}  # drawn at month end
        for file in WEB.glob("*.js"):
            wanted = set(re.findall(r'(?:\$\(|focusOn = )"([^"]+)"', file.read_text(encoding="utf-8")))
            self.assertEqual(wanted - ids, set(), file.name)


if __name__ == "__main__":
    unittest.main()
