"""Compare rules for sharing donations, using real gift sizes and real pets.

Writes reports/policies.md and .png (about a minute). Needs scripts/get_charity_data.py and
scripts/train_wait_model.py to have been run first.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.donors import MADE_UP, gift_shape, load_gifts
from everypaw.simulator import POLICIES, Settings, compare

WAITS = ROOT / "models" / "wait_predictions.csv"
NO_FUND, HUNGRY, LEFTOVERS, OPEN, OURS, NO_CHOICE = POLICIES
BASE = Settings()
LEVELS = [5, 10, 20, 35, 60, 90, 130, 180]
SHOWN = [10, 35, 90, 180]
LEAVE = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
QUEUES = {
    "Random order": dict(queue="random"),
    "Simple age-and-photo rule": dict(queue="rule"),
    "Simple rule, if photos are deleted for 3 in 10 pets": dict(queue="rule", cheats=0.3),
    "Our model (ignores photos)": dict(queue="model"),
    "Perfect prediction (can't be reached)": dict(queue="perfect"),
}
SHORT = [10, 20, 35]
CHECKS = {
    "10% leave when they can't give to the pet they wanted": dict(leave=0.1),
    "30% leave": dict(leave=0.3),
    "50% leave": dict(leave=0.5),
    "30% leave, and donors arrive with a favourite pet": dict(leave=0.3, fixed_favourite=True),
    "25% ask for all of their gift to stay with their pet": dict(keep=0.25),
    "50% ask for that": dict(keep=0.5),
    "Everyone asks for that": dict(keep=1.0),
    "Less appealing pets on top put some donors off": dict(page_pull=0.25),
    "They put many donors off": dict(page_pull=0.75),
    "Donors care less about looks": dict(appeal_pull=0.5),
    "Donors care more about looks": dict(appeal_pull=2.0),
    "Donors look at few pets": dict(attention=5.0),
    "Donors look at many pets": dict(attention=50.0),
    "Typical gift is RM 12": dict(median_gift=12.0),
    "Typical gift is RM 60": dict(median_gift=60.0),
    "No link between looks and wait": dict(appeal_wait_corr=0.0),
    "Strong link between looks and wait": dict(appeal_wait_corr=-0.7),
    "A bowl is 15% of monthly need": dict(basic=0.15),
    "A bowl is 50% of monthly need": dict(basic=0.5),
}


def job(task):
    label, settings, names, gifts, months = task
    return label, compare(settings, {n: POLICIES[n] for n in names}, *gifts, pd.read_csv(WAITS), months=months)


def ci(x):
    return np.nanmean(x), 1.96 * np.nanstd(x, ddof=1) / np.sqrt(np.isfinite(x).sum())


def crossing(xs, a, b):
    """First x where curve a drops below curve b, or None."""
    gap = np.asarray(a) - np.asarray(b)
    for i in range(len(xs) - 1):
        if gap[i] >= 0 > gap[i + 1]:
            return xs[i] + gap[i] / (gap[i] - gap[i + 1]) * (xs[i + 1] - xs[i])
    return None


def main() -> None:
    if not WAITS.exists():
        raise SystemExit(f"{WAITS} is missing. Run: python scripts/train_wait_model.py")
    real = gift_shape(load_gifts()["usd"])
    made_up = pd.read_csv(MADE_UP)
    fake = gift_shape(made_up["usual_usd"], made_up["gifts"])
    everyone = list(POLICIES)
    tasks = [(("level", d), replace(BASE, donors_per_100=d), everyone, real, 150) for d in LEVELS]
    tasks += [(("queue", d, q), replace(BASE, donors_per_100=d, **c), [OURS], real, 200) for d in SHORT for q, c in QUEUES.items()]
    tasks += [(("leave", x), replace(BASE, leave=x), [OURS, NO_CHOICE], real, 100) for x in LEAVE]
    tasks += [(("favourite", x), replace(BASE, leave=x, fixed_favourite=True), [OURS], real, 100) for x in LEAVE]
    tasks += [(("check", n), replace(BASE, **c), everyone, real, 60) for n, c in CHECKS.items()]
    tasks += [(("check", "Made-up donors instead of real ones"), BASE, everyone, fake, 60)]
    with ProcessPoolExecutor(max_workers=6) as pool:
        done = dict(pool.map(job, tasks))

    average = lambda r, name, key: np.nanmean(r[name][key])
    levels = {d: done[("level", d)] for d in LEVELS}
    base = levels[35]
    header = "| Rule | " + " | ".join(f"{d} donors" for d in SHOWN) + " |"

    out = ["# Which rule for sharing donations works best?", ""]
    out += ["**Simulated months, not real donations.** We follow 200 newly listed pets for a month. How long each pet waits and what", "our model predicted for it come from real PetFinder.my listings. How uneven the gifts are comes from 278,060 real gifts.", "How donors choose a pet, the typical gift (RM 30) and the typical monthly need (RM 100) are assumptions.", ""]
    out += ["## Pets still waiting at month end that have basic care", "", "Basic care, or one bowl, is 25% of a pet's monthly need. Columns show how many people give for every 100 pets.", ""]
    out += [header, "|---|" + "---|" * len(SHOWN)]
    out += [f"| {n} | " + " | ".join(f"{average(levels[d], n, 'basic_care'):.0%}" for d in SHOWN) + " |" for n in everyone]
    out += ["", "![Pets with basic care by number of donors](policies.png)", ""]
    out += ["- **No fund:** the most appealing pets are shown first. A pet closes when its full monthly need is met.", "- **Hungry pets shown first:** the same, but pets without basic care move to the top of the page.", "- **Share leftovers:** what a gift adds beyond the pet's full need goes to a shared fund. This was our first design.", "- **Full pets stay open:** donors may still pick a full pet, and the gift goes to the fund.", "- **No seconds until everyone has eaten:** a gift fills one bowl for the pet the donor picks and the rest goes to the fund.", "  Fed pets move down the page. Once every pet has a bowl, donors can fill the rest of their need. **This is our rule.**", "- **Donors can't choose:** everything goes to the fund.", "", "At month end the fund gives one bowl to each pet still waiting, longest predicted wait first, then shares the rest by need.", "On the website, pets listed for over 100 days go first. We follow newly listed pets only, so this doesn't test that step.", ""]
    out += ["## The full picture at 35 donors per 100 pets", "", "| Rule | Raised | Pets with nothing | Pets with basic care | Longest-waiting pets with basic care | Total need met | Money kept by the pet that got the gift |", "|---|---|---|---|---|---|---|"]
    for n in everyone:
        raised, spread = ci(base[n]["raised"])
        cells = [f"{average(base, n, k):.0%}" for k in ("nothing", "basic_care", "long_wait_care", "need_met", "to_chosen")]
        out.append(f"| {n} | RM {raised:,.0f} ± {spread:,.0f} | " + " | ".join(cells) + " |")
    no_choice = [average(done[("leave", x)], NO_CHOICE, "basic_care") for x in LEAVE]
    swap, later = (crossing(LEAVE, no_choice, [average(done[(kind, x)], OURS, "basic_care") for x in LEAVE]) for kind in ("leave", "favourite"))
    out += ["", "The money raised is the same for every rule here because we don't assume that any rule attracts more donors.", "", "**Choice has a price.** If nobody minded, taking away the choice would feed the most pets. It stops being better once"]
    out += [f"about {swap:.0%} of donors leave because they can't choose. That assumes donors rarely want a pet that has already eaten.", f"If they arrive with a favourite from the usual page and leave when it can't be picked, our rule loses donors too, and the", f"limit is about {later:.0%}. We haven't measured either with real people.", ""]
    out += ["## What does the wait-time model add?", "", "When there isn't enough for every pet, the order the fund pays in decides who gets a bowl. Longest-waiting pets with basic", "care under our rule:", "", "| Who the fund pays first | 10 donors | 20 donors | 35 donors |", "|---|---|---|---|"]
    care = lambda d, q: done[("queue", d, q)][OURS]["long_wait_care"]
    out += [f"| {q} | " + " | ".join(f"{np.nanmean(care(d, q)):.0%}" for d in SHORT) + " |" for q in QUEUES]
    random, rule, cheated, model, _ = QUEUES
    gain = lambda other: " / ".join(f"{100 * g:.1f} ± {100 * e:.1f}" for g, e in (ci(care(d, model) - care(d, other)) for d in SHORT))
    out += ["", "How many points our model adds at 10 / 20 / 35 donors:", "", f"- Against random order: {gain(random)}", f"- Against the simple rule: {gain(rule)}", f"- Against the simple rule when photos are deleted for 3 in 10 pets to look needier: {gain(cheated)}", ""]
    out += ["So the simple rule is nearly as good while everyone is honest. Deleting photos doesn't change our model's answer. A rule", "that uses only age shares that strength, and the notebook shows our model beats it by about 2 to 3 points. With enough", "money for everyone, the order makes no difference.", ""]
    out += ["Why predict at all, when the website knows how long each pet has been listed? Pets listed in the same month have waited", "equally long, so their listing dates can't separate them. Pets that have already waited over 100 days should simply go first.", ""]
    out += ["## Does it hold if the assumptions are wrong?", "", "Pets with basic care at 35 donors per 100 pets, changing one assumption at a time:", "", "| Changed assumption | " + " | ".join(everyone) + " |", "|---|" + "---|" * len(everyone)]
    line = lambda label, r: f"| {label} | " + " | ".join(f"{average(r, n, 'basic_care'):.0%}" for n in everyone) + " |"
    out += [line("None", {n: {k: v[:60] for k, v in r.items()} for n, r in base.items()})] + [line(k[1], r) for k, r in done.items() if k[0] == "check"]
    lost = [average(done[("check", n)], OURS, "raised") / average(done[("check", n)], NO_FUND, "raised") - 1 for n in ("Less appealing pets on top put some donors off", "They put many donors off")]
    out += ["", f"If less appealing pets at the top of the page put donors off, our rule raises less money than no fund: {-lost[0]:.0%} less in the first", f"case and {-lost[1]:.0%} less in the second.", ""]
    out += ["## Limits", "", "- Nobody has tested this with real donors yet. These numbers compare rules; they don't forecast money.", "- The gifts were sent by post to a US veterans charity in 1994-96, so online gifts to pets in Malaysia may differ.", "- Real listings don't show how appealing donors find each pet. We assume appealing pets tend to wait less.", "- We follow newly listed pets only. A real page also has pets that have already waited for months.", "- Without a fund, money above a pet's monthly need isn't lost; it could cover later months. We don't count that.", "- An earlier version of this report said sharing leftovers brings 99% of pets to basic care. It used yearly totals in", "  place of single gifts and counted pets that had already been adopted. That number was wrong.", ""]
    (ROOT / "reports" / "policies.md").write_text("\n".join(out), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(out))
    draw({n: [100 * average(levels[d], n, "basic_care") for d in LEVELS] for n in everyone})


def draw(curves) -> None:
    from everypaw.charts import BLUE, INK, SOFT, plt

    fig, ax = plt.subplots(figsize=(9, 4.8))
    styles = {OURS: (BLUE, 3.0, "-"), NO_FUND: (INK, 2.0, "-"), NO_CHOICE: ("#8a93a0", 2.0, "--"), LEFTOVERS: ("#8a93a0", 2.0, "-")}
    for name, (colour, width, dash) in styles.items():
        ax.plot(LEVELS, curves[name], color=colour, lw=width, ls=dash, solid_capstyle="round")
    label = lambda name, x, y, text, colour: ax.text(x, y, text, color=colour, fontsize=10, fontweight="bold" if name == OURS else "normal")
    label(NO_CHOICE, 3, 96, "Donors can't choose", SOFT)
    label(OURS, 32, 56, "No seconds until\neveryone has eaten", BLUE)
    label(LEFTOVERS, 83, 66, "Share leftovers", SOFT)
    label(NO_FUND, 100, 33, "No fund", INK)
    ax.set_xlim(0, 131)
    ax.set_ylim(0, 104)
    ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="y", color="#ececec")
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.spines["bottom"].set_visible(True)
    ax.set_xlabel("People giving this month, for every 100 pets")
    ax.set_title("Waiting pets with basic care at month end (simulated)", loc="left", fontweight="bold")
    fig.savefig(ROOT / "reports" / "policies.png")


if __name__ == "__main__":
    main()
