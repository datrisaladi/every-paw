"""Write notebooks/every_paw.ipynb, the Kaggle notebook that shows the data science.

The project code and the gift sizes are copied in from this repo each time, so the notebook can't drift
from them. The report numbers in its last table are read from reports/. Run this again after changing
any of those files. Building twice gives the same file.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "every_paw.ipynb"
FOLDER = "every_paw_files"  # where the notebook puts its copies, away from the repo's own files
EMBEDDED = [
    "src/everypaw/pets.py", "src/everypaw/wait_model.py", "src/everypaw/donors.py", "src/everypaw/simulator.py",
    "data/gift_sizes.csv",
]  # fmt: skip


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def cell(kind: str, text: str, **metadata) -> dict:
    made = {"cell_type": kind, "metadata": metadata, "source": text.strip("\n").splitlines(keepends=True)}
    return made | {"execution_count": None, "outputs": []} if kind == "code" else made


def md(text: str) -> dict:
    return cell("markdown", text)


def code(text: str) -> dict:
    return cell("code", text)


def copy_of(path: str) -> dict:
    """A cell that writes one repo file. Kaggle shows it folded."""
    return cell("code", f"%%writefile {FOLDER}/{path}\n{read(path)}", **{"_kg_hide-input": True})


def in_report(report: str, row: str, column: int, table: int = 0) -> str:
    """One number from a table in reports/. `table` counts only the tables that have this row."""
    rows = [line for line in read(f"reports/{report}.md").splitlines() if line.startswith(f"| {row} |")]
    return rows[table].strip("| ").split(" | ")[column]


def report_numbers() -> dict[str, str]:
    """The report numbers that the notebook's last cell compares with its own."""
    ours, none, no_choice = "No seconds until everyone has eaten", "No fund", "Donors can't choose"
    trees, everything = "Boosted trees", "Boosted trees, every detail"
    numbers = {
        "AUC, simple rule (80% of the data)": in_report("wait_model", "Age and photo rule", 1),
        "AUC, boosted trees (80% of the data)": in_report("wait_model", trees, 1),
        "AUC, every detail (80% of the data)": in_report("wait_model", everything, 1),
        "AUC, final test": in_report("wait_model", trees, 1, table=1),
        "AUC, average over other splits": in_report("wait_model", trees, 1, table=2),
        "AUC, pets still waiting after a month": in_report("wait_model", trees, 4, table=2),
    }
    for column, donors in ((1, 10), (2, 35), (3, 90)):
        for name in (none, ours, no_choice):
            numbers[f"{name}, {donors} donors"] = in_report("policies", name, column)
    for column, donors in ((1, 10), (2, 20), (3, 35)):
        for name in ("Simple age-and-photo rule", "Our model (ignores photos)"):
            numbers[f"{name}, {donors} donors"] = in_report("policies", name, column)
    return numbers


def cells() -> list[dict]:
    return [
        md("""
# Every Paw: no seconds until everyone has eaten

Our entry for the PetFinder.my - AI Fur Good hackathon. This notebook shows the data work behind it.

## 1. The question and the answer

**Question:** donors like to choose a pet, but then a few appealing pets get most of the money. How can a donation page
let people choose and still get basic care to as many waiting pets as possible?

1. **Our rule comes from the family dinner table: no seconds until everyone has eaten.** A gift first fills one bowl for
   the pet the donor picks. The rest goes to a shared fund for pets that are still hungry.
2. **It feeds many more pets.** With 35 donors per 100 pets, 78% of waiting pets reach basic care, against 16% with
   no fund. With only 10 donors, it is 21% against 6%.
3. **Choice has a price.** If donors couldn't choose and nobody minded, 94% would reach basic care at 35 donors.
4. **A wait model decides which pets the fund helps first.** It doesn't feed more pets. It moves bowls to the pets that wait
   longest: about 5 to 9 points more of them get basic care than in random order, but only about 1 to 1.5 points more than
   with a simple age-and-photo rule. Deleting photos doesn't change its answer.
5. **These are simulated months, never real donations.** Nobody has tested this with real donors.

*Basic care* means one bowl: 25% of what a pet needs for a month. *Waiting pets* are the ones not adopted by the end of the
month, about half of all listed pets. *Longest-waiting pets* are the ones not adopted within 100 days, about 28%. Donors are
counted for every 100 listed pets.

Most numbers in the text come from the longer runs in our project reports. A few checks are only in this notebook, and the
text says so. The cells below use fewer simulated months and can differ by a point or two. Running everything took about 1 to
2 minutes on our laptop.

The rule in full:

- A gift fills one bowl for the chosen pet. The rest goes to the fund.
- Fed pets move down the page and can't be picked again until every pet has a bowl. After that, donors may fill the rest
  of a pet's monthly need.
- At month end the fund gives one bowl to each pet still waiting, longest predicted wait first. It shares what is left by
  remaining need. On our website, pets listed for over 100 days go first. We simulate newly listed pets only, so this
  doesn't test that step.
- Donors can ask to keep all of their gift for their pet.
"""),
        md("""
## Project code (you can skip this part)

The folded cells below write our own code to files, so this notebook runs exactly what our repository runs.

- `pets.py` loads the listings and turns each one into details a model can use.
- `wait_model.py` holds the simple rule, the models and the tests for them.
- `donors.py` measures how uneven gifts are.
- `simulator.py` runs one month of donations under each rule.
- `gift_sizes.csv` counts how many real gifts there were of each size (KDD Cup 1998, credit at the end).
"""),
        code(f"""
import os
import sys
import time
from pathlib import Path

START = time.time()
CODE = Path("{FOLDER}")
for folder in ("src/everypaw", "data"):
    (CODE / folder).mkdir(parents=True, exist_ok=True)
"""),
        *[copy_of(path) for path in EMBEDDED],
        code("""
from dataclasses import replace

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str((CODE / "src").resolve()))
from everypaw.donors import GIFT_SIZES, gift_shape, top_share
from everypaw.pets import CATEGORICAL, LONG_WAIT, SAFE_NUMERIC, load_listings, make_features
from everypaw.simulator import POLICIES, Settings, compare
from everypaw.wait_model import (
    EVERY_DETAIL, RULE, calibration_table, cross_validate, make_models, rescuer_interval, score, score_groups,
    split_rescuers,
)

BLUE, DARK, GREY, LIGHT = "#257de0", "#4a4f57", "#8a93a0", "#c9ced6"
plt.rcParams.update({
    "figure.figsize": (8, 4), "figure.dpi": 100, "font.size": 10, "axes.titlelocation": "left",
    "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.edgecolor": "#d9d9d9", "axes.labelcolor": "#666666", "xtick.major.size": 0, "ytick.major.size": 0,
})
percent = "{:.0%}".format
print("Python", sys.version.split()[0], "| pandas", pd.__version__, "| scikit-learn", sklearn.__version__)
"""),
        md("""
## 2. A first look at the listings

**Takeaway: 28% of pets are not adopted within 100 days. Pets up to 3 months old are the least likely to wait that long.**

Each listing says how soon the pet was adopted. We show only totals here, never a single listing.
"""),
        code("""
KAGGLE = Path("/kaggle/input")
PLACES = [
    os.environ.get("EVERYPAW_DATA", ""),
    KAGGLE / "competitions/petfinder-ai-fur-good",
    KAGGLE / "petfinder-ai-fur-good",
    KAGGLE,
    "data/raw/kagglehub/competitions/petfinder-ai-fur-good",
    "../data/raw/kagglehub/competitions/petfinder-ai-fur-good",
]


def find_adoption_folder():
    \"\"\"Check a few exact places. The data has 174,000 files, so searching all of it would be slow.\"\"\"
    for place in filter(None, PLACES):
        for inner in ("petfinder-adoption-prediction/train", "petfinder-adoption-prediction"):
            if (Path(place) / inner / "train.csv").is_file():
                return Path(place) / inner
    attached = [f.name for f in KAGGLE.iterdir()] if KAGGLE.is_dir() else []
    raise FileNotFoundError(
        "The pet data isn't here. On Kaggle, click Add Input and attach the competition "
        "'PetFinder.my - AI Fur Good', then run all cells again. "
        f"Folders in /kaggle/input now: {', '.join(attached) or 'none'}."
    )


listings = load_listings(find_adoption_folder())
X, speed = make_features(listings), listings["AdoptionSpeed"].to_numpy()
y, rescuers = (speed == LONG_WAIT).astype(int), listings["RescuerID"].to_numpy()
kind = X["type"].map({1: "Dogs", 2: "Cats"})
print(f"{len(y):,} listings from {len(np.unique(rescuers)):,} rescuers. {y.mean():.0%} were not adopted within 100 days.")

waits = ["Same day", "Within a week", "Within a month", "Within 3 months", "Not within 100 days"]
adopted = pd.Categorical.from_codes(speed, waits, ordered=True)
pd.crosstab(pd.Series(adopted, name="Adopted"), kind.rename("Share of"), normalize="columns").map(percent)
"""),
        code("""
AGES = ["Up to 3 months", "4 to 12 months", "1 to 3 years", "Over 3 years"]
age = pd.cut(X["age_months"], [-1, 3, 12, 36, np.inf], labels=AGES)
long_wait = 100 * pd.crosstab(age, kind, values=y, aggfunc="mean")

fig, ax = plt.subplots(figsize=(8, 3.6))
for name, colour, shift in (("Dogs", DARK, -0.19), ("Cats", LIGHT, 0.19)):
    bars = ax.bar(np.arange(4) + shift, long_wait[name], 0.36, color=colour)
    ax.bar_label(bars, fmt="%.0f%%", padding=2)
    ax.text(shift, 1, name, ha="center", color="white" if name == "Dogs" else "black")
ax.set_xticks(range(4), AGES)
ax.set_yticks([])
ax.set_ylim(0, 50)
ax.set_title("Puppies and kittens are the least likely to wait more than 100 days")
plt.show()
"""),
        md("""
## 3. The wait model: which pets will wait longest?

When the fund can't feed every pet, someone has to go first. We want that to be the pets that will wait longest.
A website knows how long each pet has been listed, but pets listed in the same month have all waited about as long. So we
predict the chance that a pet is not adopted within 100 days.

**How we test it fairly**

- One rescuer's pets are alike, so a rescuer's pets never appear in both training and testing.
- We compare models on 80% of the data. We pick the one with the highest average precision, but only from those that skip
  easy-to-change details.
- Only the picked model is tried on the other 20%, next to the simple rule.
- The settings of the trees are fixed by hand in `wait_model.py`. Our project has no automatic search for better ones.

**What we leave out on purpose.** A rescuer could delete photos in a minute to make a pet look needier. So our model
ignores photos, videos, fee, name and description. The simple rule uses age and photo count, and the age-only rule uses only
age. The last row below uses every detail, to show what leaving some out costs. We never pick it. The age-only rule and the simple
rule's result on the final test are only in this notebook, not in our reports.

**Takeaway: boosted trees beat the simple rule. Leaving out the easy-to-change details costs a little accuracy** (AUC 0.727
against 0.743).

How to read the columns:

- *AUC*: take one pet that waited long and one that didn't. How often does the model give the first one the higher chance?
  0.5 is guessing and 1.0 is perfect.
- *Average precision*: go down the list from the highest chance. How many of the pets so far really waited long? This is the
  average along the way. Guessing gives about 0.28 and 1.0 is perfect.
- *Brier error*: the average squared gap between the chance and what happened (1 for a long wait, 0 if not). Lower is better.
- *Top quarter*: how many of all long-waiting pets are in the quarter the model puts first. Guessing finds 25%.
"""),
        code("""
def model_table(scores):
    table = pd.DataFrame(scores).T
    return pd.DataFrame({
        "AUC": table["auc"].map("{:.3f}".format),
        "Average precision": table["average_precision"].map("{:.3f}".format),
        "Brier error": table["brier"].map("{:.3f}".format),
        "Long-waiting pets found in the top quarter": table["found_in_first_quarter"].map(percent),
    })


AGE_ONLY = "Age-only rule"
no_photos = X.assign(photos=0.0)  # if every pet has 0 photos, the simple rule can only use age

dev, test = split_rescuers(y, rescuers)
compared = {}
for name, model, details in [(AGE_ONLY, RULE, no_photos)] + [(name, name, X) for name in make_models()]:
    p, _ = cross_validate(model, details.iloc[dev], y[dev], rescuers[dev])
    compared[name] = score(y[dev], p, speed[dev])
model_table(compared)
"""),
        md("""
**Takeaway: on rescuers it has never seen, the percentages mean what they say.** When the model says 36%, about 36% of
those pets really wait long.

We chose the model before testing it on these pets. The simple rule scores lower on the same pets, and the cell prints both.
"""),
        code("""
OUR_MODEL = max((n for n in compared if n != EVERY_DETAIL), key=lambda n: compared[n]["average_precision"])
our_model, simple_rule = (make_models()[name].fit(X.iloc[dev], y[dev]) for name in (OUR_MODEL, RULE))
p_test = our_model.predict_proba(X.iloc[test])[:, 1]
final = score(y[test], p_test, speed[test])
low, high = rescuer_interval(y[test], p_test, rescuers[test], repeats=200)
rule_auc = roc_auc_score(y[test], simple_rule.predict_proba(X.iloc[test])[:, 1])
print(f"AUC on {len(test):,} unseen pets")
print(f"{OUR_MODEL}: {final['auc']:.3f} (95% range {low:.2f} to {high:.2f})")
print(f"{RULE}: {rule_auc:.3f}")

groups = calibration_table(y[test], p_test)
fig, ax = plt.subplots(figsize=(4.6, 4.2))
ax.plot([0, 70], [0, 70], color=LIGHT, lw=1.5)
ax.text(46, 40, "perfect match", color="#666666")
ax.plot(100 * groups["predicted"], 100 * groups["actual"], "o", color=BLUE, ms=8)
for g in groups.itertuples():
    ax.annotate(f"{g.actual:.0%}", (100 * g.predicted, 100 * g.actual), (-8, 6), textcoords="offset points", ha="right")
ax.set(xlim=(0, 70), ylim=(0, 70), xlabel="Predicted chance of a long wait (%)", ylabel="Pets that really waited long (%)")
ax.set_title("Predictions are close to what happened")
plt.show()
"""),
        md("""
**Takeaway: a typical AUC is 0.735, a useful but modest result.** One split can be lucky, so we repeat the test on five
other splits (our report uses ten).

The last column matters most, because the fund pays at month end, when the easy cases have gone home. For pets still
waiting after a month the job is harder (0.687).
"""),
        code("""
SPLITS = 101
again = {AGE_ONLY: cross_validate(RULE, no_photos, y, rescuers, SPLITS)}
again |= {name: cross_validate(name, X, y, rescuers, SPLITS) for name in (RULE, OUR_MODEL)}
still = speed >= 3  # not adopted within the first month
rows = {}
for name, (p, fold) in again.items():
    aucs = [roc_auc_score(y[fold == k], p[fold == k]) for k in range(5)]
    rows[name] = {
        "Average AUC": np.mean(aucs), "Lowest": min(aucs), "Highest": max(aucs),
        "AUC on pets still waiting after a month": roc_auc_score(y[still], p[still]),
    }
stable = pd.DataFrame(rows).T
stable.round(3)
"""),
        md("""
**Takeaway: age matters most, then breed.** The chart lists everything our model uses. We mix up one detail at a time between
the final test pets and measure how much AUC is lost. Details that say similar things, such as vaccinated and dewormed, can
hide each other here. Only this notebook runs this check.

Rescuers type in the age, the breed, the number of pets and whether they are sterilized, so someone could still lie about
those. Section 6 tries a lie about age. The model finds patterns, not causes.
"""),
        code("""
rng, lost = np.random.default_rng(0), {}
for detail in SAFE_NUMERIC + CATEGORICAL:
    mixed, aucs = X.iloc[test].copy(), []
    for _ in range(5):
        mixed[detail] = rng.permutation(mixed[detail].to_numpy())
        aucs.append(roc_auc_score(y[test], our_model.predict_proba(mixed)[:, 1]))
    lost[detail] = final["auc"] - np.mean(aucs)
plain = {"age_months": "age", "quantity": "number of pets", "fur_length": "fur length", "is_mixed": "mixed breed or not",
         "colours": "number of colours", "colour": "main colour", "type": "dog or cat"}
lost = pd.Series(lost).rename(plain).sort_values().round(3) + 0.0

fig, ax = plt.subplots(figsize=(8, 4.4))
ax.bar_label(ax.barh(lost.index, lost, 0.7, color=GREY), fmt="%.3f", padding=3)
ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
ax.set_title("AUC lost when one detail is mixed up between pets")
plt.show()
"""),
        md("""
**Where it fails: young pets.** The model separates pets over 1 year old quite well (AUC 0.758). It is weaker for pets up to
3 months (0.678) and from 4 to 12 months (0.665), and those are most of the listings. It is also weaker for cats than for
dogs.

One design choice follows from this work. Donors on our page see "next in line", never a predicted wait, because a label
like that could put adopters off. Only the rescuer sees the prediction.
"""),
        code("""
age_test = pd.cut(X["age_months"].iloc[test], [-1, 3, 12, np.inf], labels=["Up to 3 months", "4 to 12 months", "Over 1 year"])
by_kind = score_groups(y[test], p_test, kind.iloc[test])
by_age = score_groups(y[test], p_test, age_test.astype(str))
where = pd.concat([by_kind, by_age]).set_index("group")
where.assign(auc=where["auc"].round(3), predicted=where["predicted"].map(percent), actual=where["actual"].map(percent))
"""),
        md("""
## 4. How uneven are real gifts?

**Takeaway: most gifts are small, but the largest 10% of gifts bring in 25% of the money.** We use this real spread in the
simulation. Our result doesn't depend on it much: section 7 also tries gifts that are all the same size.

These are 278,060 real gifts, sent by post to a US veterans charity in 1994-96. They weren't for pets, online or in
Malaysia. So we use only how uneven they are, not the dollar amounts. Sizes given by fewer than 10 people are left out
(0.2% of gifts), so the cell below finds slightly less than 25%.
"""),
        code("""
gifts = pd.read_csv(GIFT_SIZES)
each = np.repeat(gifts["usd"].to_numpy(), gifts["gifts"].astype(int))
print(f"Typical (median) gift: ${np.median(each):.0f}. Largest 10% of gifts: {top_share(each):.0%} of the money.")

sizes = ["Under $10", "$10-14", "$15-19", "$20-24", "$25-49", "$50 or more"]
bucket = np.digitize(each, [10, 15, 20, 25, 50])
fig, ax = plt.subplots(figsize=(8, 3.6))
for name, weight, colour, shift in (("Share of gifts", None, LIGHT, -0.19), ("Share of money", each, DARK, 0.19)):
    total = np.bincount(bucket, weights=weight, minlength=6)
    bars = ax.bar(np.arange(6) + shift, 100 * total / total.sum(), 0.36, color=colour, label=name)
    ax.bar_label(bars, fmt="%.0f%%", padding=2)
ax.set_xticks(range(6), sizes)
ax.set_yticks([])
ax.set_ylim(0, 35)
ax.legend(frameon=False)
ax.set_title("Gifts of $25 or more are few, but bring in over a quarter of the money")
plt.show()
"""),
        md("""
## 5. Which rule feeds the most pets?

We simulate a month with 200 newly listed pets. Every rule faces the same pets, the same donors and the same gifts.

| From real data | Our assumptions |
|---|---|
| How long each pet waits | How donors choose: they prefer appealing pets and pets near the top of the page |
| What the model predicted for it, without having seen its rescuer | Typical gift RM 30, typical monthly need RM 100 |
| How uneven gifts are | Appealing pets tend to wait less |

The rules:

- **No fund:** appealing pets are shown first. A pet closes when its full monthly need is met.
- **No fund, hungry pets shown first:** the same, but pets without basic care move to the top.
- **Share leftovers:** what a gift adds beyond the pet's full need goes to a fund.
- **Full pets stay open:** donors may still pick a full pet, and the gift goes to the fund.
- **No seconds until everyone has eaten:** our rule.
- **Donors can't choose:** everything goes to the fund.

**What we count.** *Waiting pets* are the ones still not adopted at month end, about 100 of the 200. So 78% means about 78
pets, not 156. *Longest-waiting pets* are the ones not adopted within 100 days, about 56 of the 200.

**Takeaway: while money is short, our rule feeds more pets than any other rule that lets donors choose.** With 35 donors per
100 pets it reaches 78%, and the next best reaches 48%. With 90 donors, "Full pets stay open" also reaches everyone.
"Donors can't choose" reaches more than our rule at 10 and 35 donors, if nobody minds losing the choice.

**A correction.** Our first design was "Share leftovers", and an early version of our report said it brings 99% of pets to
basic care. That was wrong. We had used yearly totals in place of single gifts, so each gift was far too large. We had also
counted pets that were already adopted. Done properly, that design reaches 30% with 35 donors.

To save time we simulate 60 months for each rule here, and 30 when there are 90 donors or more. Our report uses 150.
"""),
        code("""
NO_FUND, HUNGRY, LEFTOVERS, OPEN, OURS, NO_CHOICE = POLICIES
BASE = Settings()
shape = gift_shape(gifts["usd"], gifts["gifts"])

# Every prediction comes from a model that never saw the pet's rescuer.
photos_deleted, _ = cross_validate(RULE, X, y, rescuers, SPLITS, X_test=X.assign(photos=0.0))
pets = pd.DataFrame({
    "speed": speed, "rule": again[RULE][0], "model": again[OUR_MODEL][0], "rule_photos_deleted": photos_deleted,
})
print(f"Of 200 listed pets, about {200 * still.mean():.0f} still wait at month end and {200 * y.mean():.0f} wait over 100 days.")


def simulate(rules, months=60, pets=pets, shape=shape, **changes):
    return compare(replace(BASE, **changes), {r: POLICIES[r] for r in rules}, *shape, pets, months=months)


levels = {d: simulate(POLICIES, months=60 if d < 90 else 30, donors_per_100=d) for d in (10, 35, 90, 180)}
care = pd.DataFrame({d: {r: np.nanmean(result[r]["basic_care"]) for r in POLICIES} for d, result in levels.items()})
care.rename(columns="{} donors".format).map(percent)
"""),
        code("""
order = [NO_FUND, HUNGRY, LEFTOVERS, OPEN, OURS, NO_CHOICE][::-1]
fig, axes = plt.subplots(1, 4, figsize=(10, 3.4), sharey=True)
for ax, donors in zip(axes, care):
    bars = ax.barh(order, 100 * care.loc[order, donors], 0.7, color=[BLUE if r == OURS else LIGHT for r in order])
    ax.bar_label(bars, fmt="%.0f%%", padding=3)
    ax.set_xlim(0, 125)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.set_title(f"{donors} donors", fontsize=10, fontweight="normal")
axes[0].get_yticklabels()[order.index(OURS)].set(color=BLUE, fontweight="bold")
fig.suptitle("Waiting pets with basic care, by donors per 100 pets (simulated)", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
plt.show()
"""),
        md("""
**Takeaway: feeding more pets means less of each gift stays with the chosen pet.** Under our rule 53% of the money stays
with the pet that got the gift, and the rest feeds other pets. A donation page must say this clearly before people give.

All numbers are for 35 donors per 100 pets. No rule is assumed to attract more donors, so the money raised is the same.
"""),
        code("""
columns = {
    "nothing": "Pets with nothing", "basic_care": "Pets with basic care", "long_wait_care": "Longest-waiting pets with basic care",
    "need_met": "Total need met", "to_chosen": "Money kept by the pet that got the gift",
}
pd.DataFrame({title: {r: np.nanmean(levels[35][r][key]) for r in POLICIES} for key, title in columns.items()}).map(percent)
"""),
        md("""
## 6. What choice costs, and what the model adds

**Takeaway: taking away choice feeds more pets only while few donors leave because of it.** If nobody minds our rule, it
catches up once about 22% of donors leave.

But donors may mind our rule too. If they arrive with a favourite pet and leave when it has already eaten, our rule only
catches up at about 44%. If half of them keep all of their gift for their pet, it is about 43%. The second check is only in
this notebook.

We don't know the real shares, because we haven't asked real people. The simulation also assumes that nobody leaves our rule
because their gift is split.
"""),
        code("""
LEAVE = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]


def care_by_leavers(rule, **changes):
    return [100 * np.nanmean(simulate([rule], leave=x, **changes)[rule]["basic_care"]) for x in LEAVE]


no_choice = care_by_leavers(NO_CHOICE)
fine, half_keep = care_by_leavers(OURS), care_by_leavers(OURS, keep=0.5)
favourite = care_by_leavers(OURS, fixed_favourite=True)
percents = [100 * x for x in LEAVE]
print("Our rule catches up with no choice when this many donors leave because they can't choose:")
cases = {"nobody minds our rule": fine, "half keep all of their gift": half_keep, "they arrive with a favourite pet": favourite}
for case, ours in cases.items():
    print(f"  {np.interp(0, np.subtract(ours, no_choice), percents):.0f}% if {case}")

fig, ax = plt.subplots()
ax.plot(percents, no_choice, color=GREY, lw=2)
ax.text(51, no_choice[-1], NO_CHOICE, color="#666666", va="center")
ax.plot(percents, fine, color=BLUE, lw=3)
ax.text(51, fine[-1], "Our rule", color=BLUE, fontweight="bold", va="center")
ax.plot(percents, half_keep, "--", color=BLUE, lw=2)
ax.text(51, half_keep[-1] + 5, "Our rule, if half of donors\\nkeep all of their gift", color=BLUE, va="center")
for ours in (fine, half_keep):
    swap = np.interp(0, np.subtract(ours, no_choice), percents)
    ax.annotate(f"equal at {swap:.0f}%", (swap, np.interp(swap, percents, ours)), (0, 26), textcoords="offset points",
                arrowprops={"arrowstyle": "-", "color": GREY})
ax.set(xlim=(0, 50), ylim=(0, 100), xlabel="Donors who leave when they can't give to the pet they wanted (%)")
ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.grid(axis="y", color="#ececec")
ax.set_title("Waiting pets with basic care, 35 donors per 100 pets (simulated)")
plt.show()
"""),
        md("""
**Takeaway: the model doesn't feed more pets. It changes which pets are fed.** In any order, about the same share of all
waiting pets gets basic care. Our model moves bowls to the pets that wait longest: about 5 to 9 points more of them get basic
care than in random order. Over the simple age-and-photo rule that gain is only about 1 to 1.5 points while everyone is honest.

**Deleting photos doesn't change its answer.** If photos are deleted for 3 in 10 pets to look needier,
the simple rule gets worse and our model's lead grows to 3 to 7 points. An age-only rule can't be fooled by photos either. Our
model beats it by about 2 to 3 points.

**A lie about age can still fool our model.** If an age of at least 4 years is typed for 3 in 10 pets, it loses about 1 to 3
points. Under the same lie the simple rule is as good or slightly better. So a person should check ages before the fund pays.

The age-only rule, the lie about age and the count of all waiting pets are only in this notebook, not in our reports.

Perfect prediction shows how much room is left. With enough money for every pet, the order makes no difference. Pets that have
already waited over 100 days should simply go first.

These differences are small, so we simulate 200 months here, as in our report.
"""),
        code("""
# The models learn from honest listings. Then some rescuers type an age of at least 4 years.
older = X.assign(age_months=X["age_months"].clip(lower=48.0))
rule_older, _ = cross_validate(RULE, X, y, rescuers, SPLITS, X_test=older)
model_older, _ = cross_validate(OUR_MODEL, X, y, rescuers, SPLITS, X_test=older)

# The simulator only lets rescuers fool the simple rule. To test other scores, we put them in the rule's columns.
QUEUES = {
    "Random order": {"queue": "random"},
    "Simple rule, photos deleted for 3 in 10 pets": {"queue": "rule", "cheats": 0.3},
    AGE_ONLY: {"queue": "rule", "pets": pets.assign(rule=again[AGE_ONLY][0])},
    "Our model, older age typed for 3 in 10 pets": {
        "queue": "rule", "cheats": 0.3, "pets": pets.assign(rule=pets["model"], rule_photos_deleted=model_older),
    },
    "Simple rule, older age typed for 3 in 10 pets": {
        "queue": "rule", "cheats": 0.3, "pets": pets.assign(rule_photos_deleted=rule_older),
    },
    "Simple age-and-photo rule": {"queue": "rule"},
    "Our model (ignores photos)": {"queue": "model"},
    "Perfect prediction (can't be reached)": {"queue": "perfect"},
}
RANDOM, PHOTOS_DELETED, _, MODEL_FOOLED, RULE_FOOLED, SIMPLE, MODEL, PERFECT = QUEUES
served = {
    (name, donors): simulate([OURS], months=200, donors_per_100=donors, **change)[OURS]
    for donors in (10, 20, 35) for name, change in QUEUES.items()
}


def average_and_range(x):
    \"\"\"Average over the simulated months, and half the width of its 95% range.\"\"\"
    return np.nanmean(x), 1.96 * np.nanstd(x, ddof=1) / np.sqrt(np.isfinite(x).sum())


def print_gain(name, other, measure="long_wait_care"):
    gains = [average_and_range(served[name, d][measure] - served[other, d][measure]) for d in (10, 20, 35)]
    print(f"  {name} against {other}:".ljust(105), " / ".join(f"{100 * g:+.1f} ± {100 * r:.1f}" for g, r in gains))


print("Points gained at 10 / 20 / 35 donors per 100 pets")
print("Longest-waiting pets with basic care:")
for other in (RANDOM, SIMPLE, PHOTOS_DELETED, AGE_ONLY):
    print_gain(MODEL, other)
print_gain(MODEL_FOOLED, MODEL)
print_gain(MODEL_FOOLED, RULE_FOOLED)
print("All waiting pets with basic care:")
print_gain(MODEL, RANDOM, "basic_care")
first, everyone = (
    pd.DataFrame({f"{d} donors": {name: np.nanmean(served[name, d][measure]) for name in QUEUES} for d in (10, 20, 35)})
    for measure in ("long_wait_care", "basic_care")
)
pd.concat({"Longest-waiting pets with basic care": first, "All waiting pets with basic care": everyone}, axis=1).map(percent)
"""),
        code("""
names = first["20 donors"].sort_values().index
fig, ax = plt.subplots(figsize=(8, 3.8))
bars = ax.barh(names, 100 * first.loc[names, "20 donors"], 0.7, color=[BLUE if n == MODEL else LIGHT for n in names])
ax.bar_label(bars, fmt="%.0f%%", padding=3)
ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
ax.set_title("Longest-waiting pets with basic care, by who the fund pays first\\n(simulated, 20 donors per 100 pets)", x=-0.5)
plt.show()
"""),
        md("""
## 7. What would change our mind?

We change one assumption at a time and run the months again, with 35 donors per 100 pets.

**Takeaway: our rule stays ahead of no fund every time, but the size of gifts, the size of a bowl and how donors react
matter a lot.**

- If the typical gift is RM 12 instead of RM 30, our rule reaches only 23% of waiting pets.
- If a bowl is 50% of monthly need instead of 25%, it reaches 31%.
- **If everyone keeps all of their gift for their pet, our rule is no longer the best one with choice.** It reaches 34%, and
  "Full pets stay open" reaches 48%.
- If less appealing pets at the top of the page put many donors off, our rule raises 26% less money than no fund. It still
  feeds more pets (54%).
- If every gift is the same size, with the same total, our rule keeps most of its lead. So it doesn't need a few very large
  gifts. This check is only in this notebook.
"""),
        code("""
size, chance = shape
same_size = (np.array([size @ chance]), np.array([1.0]))  # every gift is the average gift
CHECKS = {
    "Every gift is the same size": {"shape": same_size},
    "Typical gift is RM 12": {"median_gift": 12.0},
    "Typical gift is RM 60": {"median_gift": 60.0},
    "A bowl is 15% of monthly need": {"basic": 0.15},
    "A bowl is 50% of monthly need": {"basic": 0.5},
    "Half of donors keep all of their gift for their pet": {"keep": 0.5},
    "All donors keep all of their gift for their pet": {"keep": 1.0},
    "Pets on top put many donors off": {"page_pull": 0.75},
    "30% leave if they can't give to the pet they wanted": {"leave": 0.3},
    "Strong link between looks and wait": {"appeal_wait_corr": -0.7},
}
SOME = [NO_FUND, OPEN, OURS]


def care_and_money(results):
    table = pd.DataFrame({r: {n: np.nanmean(result[r]["basic_care"]) for n, result in results.items()} for r in SOME})
    table["Money raised by our rule against no fund"] = [
        np.mean(result[OURS]["raised"]) / np.mean(result[NO_FUND]["raised"]) - 1 for result in results.values()
    ]
    return table


effect = care_and_money({"Nothing changed": levels[35]} | {name: simulate(SOME, **change) for name, change in CHECKS.items()})
effect = effect.sort_values(OURS)
effect.map(percent)
"""),
        code("""
base = 100 * effect.loc["Nothing changed", OURS]
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.axvline(base, color=LIGHT, lw=1.5, zorder=0)
ax.hlines(effect.index, 100 * effect[NO_FUND], 100 * effect[OURS], color="#ececec", lw=3, zorder=0)
ax.plot(100 * effect[NO_FUND], effect.index, "o", color=GREY, ms=7)
ax.plot(100 * effect[OURS], effect.index, "o", color=BLUE, ms=8)
for name, value in effect[OURS].items():
    ax.annotate(f"{value:.0%}", (100 * value, name), (8, 0), textcoords="offset points", va="center")
top = len(effect) - 1
ax.annotate("No fund", (100 * effect[NO_FUND].iloc[-1], top), (0, 9), textcoords="offset points", ha="center", color="#666666")
ax.annotate("Our rule", (100 * effect[OURS].iloc[-1], top), (0, 9), textcoords="offset points", ha="center", color=BLUE, fontweight="bold")
ax.set(xlim=(0, 108), ylim=(-0.6, top + 0.9))
ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
ax.set_title("Waiting pets with basic care when one assumption changes (simulated)", x=-0.6)
plt.show()
"""),
        md("""
### When would another rule with choice be better?

**Takeaway: "Full pets stay open" catches up when about 7 in 10 donors keep all of their gift, or when our rule raises about 35%
less money than no fund.** Real donors could reach either point, so we have to ask them.

We make both problems worse step by step. For pets on top putting donors off, the check above used a strength of 0.75. Only
this notebook runs these checks.
"""),
        code("""
worse = {f"{share:.0%} of donors keep all of their gift": simulate(SOME, keep=share) for share in (0.6, 0.7, 0.8)}
for pull in (1.0, 1.25, 1.5):
    worse[f"Pets on top put donors off (strength {pull})"] = simulate(SOME, page_pull=pull)
care_and_money(worse).map(percent)
"""),
        md("""
### The test we still need

No simulation can tell us how people feel about sharing. First we ask about 30
adults with one short form and pretend money. If that goes well, a larger test with hundreds of people shows each person one
of three pages at random: no fund, our rule, or no choice of pet. We would count:

| What we would count | What would change our mind |
|---|---|
| How many people leave when they can't choose a pet | If nobody minds our rule, "Donors can't choose" feeds more pets when fewer than about 22% leave. If donors arrive with a favourite pet, that limit is about 44%. We'll work it out again with the shares we measure |
| How many ask to keep all of their gift for their pet | At 50% our rule still leads. From about 70%, "Full pets stay open" is better |
| How many leave our rule, because hungry pets come first or because their gift is split | If our rule loses more than about 35% of the money, "Full pets stay open" feeds more pets, so we'd switch to it |
| How much people give, and what a month of basic care costs a rescuer | Smaller gifts or bigger bowls mean fewer pets are fed under every rule |
"""),
        md("""
## 8. Limits and sources

**Limits**

- Nobody has tested this with real donors. The numbers compare rules. They don't forecast money.
- The gifts were sent by post to a US veterans charity in 1994-96. Online gifts to pets in Malaysia may differ.
- The listings don't show how appealing donors find each pet. We assume appealing pets tend to wait less.
- We follow newly listed pets only. A real page also has pets that have already waited for months.
- Without a fund, money above a pet's monthly need isn't lost. It could cover later months, and we don't count that.
- The adoption records are historical, so patterns may have changed. We know that a pet waited more than 100 days, but not how
  much longer.

**Sources**

- Pet listings: PetFinder.my, from the data of this hackathon. This notebook shows totals only.
- Gift sizes: KDD Cup 1998 (Parsa, I., 1998), UCI Machine Learning Repository, CC BY 4.0,
  https://doi.org/10.24432/C5401H. Changes: we kept only how many gifts there were of each size.

### Do these numbers match our reports?

Yes. When we ran this notebook ourselves, the model results were the same as in our reports or almost the same, and the
simulated results were within about 2 points. Some are a little lower because rare large gifts are left out here. The table
shows your run. For simulated numbers, ± is the 95% range for the average.
"""),
        code(f"""
REPORT = {json.dumps(report_numbers(), indent=4, ensure_ascii=False)}

run = {{
    "AUC, simple rule (80% of the data)": compared[RULE]["auc"],
    "AUC, boosted trees (80% of the data)": compared["Boosted trees"]["auc"],
    "AUC, every detail (80% of the data)": compared[EVERY_DETAIL]["auc"],
    "AUC, final test": final["auc"],
    "AUC, average over other splits": stable.loc[OUR_MODEL, "Average AUC"],
    "AUC, pets still waiting after a month": stable.loc[OUR_MODEL, "AUC on pets still waiting after a month"],
}}
months = {{f"{{r}}, {{d}} donors": levels[d][r]["basic_care"] for d in (10, 35, 90) for r in (NO_FUND, OURS, NO_CHOICE)}}
months |= {{f"{{name}}, {{d}} donors": served[name, d]["long_wait_care"] for d in (10, 20, 35) for name in (SIMPLE, MODEL)}}
this_run = {{name: f"{{value:.3f}}" for name, value in run.items()}}
for name, values in months.items():
    middle, spread = average_and_range(values)
    this_run[name] = f"{{100 * middle:.0f}}% ± {{100 * spread:.1f}}"
print(f"Whole notebook: {{(time.time() - START) / 60:.1f}} minutes")
pd.DataFrame({{"Our reports": REPORT, "This run": this_run}})
"""),
    ]


def notebook() -> str:
    book = {
        "cells": cells(),
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    return json.dumps(book, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    NOTEBOOK.parent.mkdir(exist_ok=True)
    NOTEBOOK.write_text(notebook(), encoding="utf-8", newline="\n")
    print(f"Wrote {NOTEBOOK}")
