"""Compare ways of sharing donations. Writes reports/policies.md and .png (about a minute)."""

import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.donors import gift_shape, load_pet_donors
from everypaw.simulator import POLICIES, Policy, Settings, compare

POPULAR, WAIT, EQUAL, OURS = "Popular first", "Longest wait first", "Equal split", "Popular first + fund"
BASE = Settings()
SCARCE = replace(BASE, visitors=80)
CHECKS = {
    "Few visitors (80)": dict(visitors=80),
    "Many visitors (400)": dict(visitors=400),
    "Page looks don't affect giving": dict(page_pull=0.0),
    "Page looks matter twice as much": dict(page_pull=0.5),
    "Donors care less about looks": dict(appeal_pull=0.5),
    "Donors care more about looks": dict(appeal_pull=2.0),
    "Donors look at few pets": dict(attention=5.0),
    "Donors look at many pets": dict(attention=50.0),
    "Small gifts (RM 12)": dict(median_gift=12.0),
    "No link between looks and wait": dict(appeal_wait_corr=0.0),
}
LEAVE = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]


def job(task):
    label, settings, policies, cap, months, put_off = task
    gifts, prob = gift_shape(load_pet_donors(), cap)
    result = compare(settings, policies, gifts, prob, months=months, put_off=put_off)
    return label, result


def ci(x):
    return x.mean(), 1.96 * x.std(ddof=1) / np.sqrt(len(x))


def crossing(xs, ys, target):
    """First x where a falling curve drops below target, or None if it never does."""
    for x0, x1, y0, y1 in zip(xs, xs[1:], ys, ys[1:]):
        if y0 >= target > y1:
            return x0 + (y0 - target) / (y0 - y1) * (x1 - x0)
    return None


def main() -> None:
    pick = lambda *names: {n: POLICIES[n] for n in names}
    tasks = [(("main", i), BASE, {n: p}, 0.99, 200, None) for i, (n, p) in enumerate(POLICIES.items())]
    tasks += [(("leave", n, x), BASE, pick(n), 0.99, 80, {n: x}) for x in LEAVE for n in (OURS, EQUAL)]
    tasks += [(("skill", k), replace(SCARCE, wait_skill=k), pick(OURS), 0.99, 150, None) for k in (0.0, 0.3, 0.5, 0.7, 0.9)]
    tasks += [(("payout", n), BASE, {n: Policy(overflow=True, payout=n)}, 0.99, 100, None) for n in ("month_end", "forecast")]
    tasks += [(("check", n), replace(BASE, **c), pick(POPULAR, OURS, EQUAL), 0.99, 60, None) for n, c in CHECKS.items()]
    tasks += [(("check", "Fewer very large gifts"), BASE, pick(POPULAR, OURS, EQUAL), 0.75, 60, None)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        done = dict(pool.map(job, tasks))

    main_runs = {n: done[("main", i)][n] for i, n in enumerate(POLICIES)}
    leave = {n: [done[("leave", n, x)][n] for x in LEAVE] for n in (OURS, EQUAL)}
    popular_need = main_runs[POPULAR]["need_met"].mean()
    ours_need = main_runs[OURS]["need_met"].mean()
    ours_limit = crossing(LEAVE, [r["need_met"].mean() for r in leave[OURS]], popular_need)
    equal_limit = crossing(LEAVE, [r["need_met"].mean() for r in leave[EQUAL]], ours_need)
    as_text = lambda x: f"{x:.0%}" if x is not None else f"more than {LEAVE[-1]:.0%}"

    out = ["# Which way of sharing donations works best?", ""]
    out += ["**Simulated results.** Only the spread of gift sizes comes from real donors. Pets, visitors and how", "donors choose are assumptions (see `Settings` in `src/everypaw/simulator.py`).", ""]
    out += ["| Policy | Raised per month | Pets with nothing | Pets reaching basic care | Longest-waiting pets reaching basic care | Total need met |", "|---|---|---|---|---|---|"]
    for name, r in main_runs.items():
        raised, spread = ci(r["raised"])
        out.append(f"| {name} | RM {raised:,.0f} ± {spread:,.0f} | {r['zero'].mean():.0%} | {r['basic_care'].mean():.0%} | {r['long_wait_care'].mean():.0%} | {r['need_met'].mean():.0%} |")
    out += ["", f"Basic care means at least {BASE.minimum:.0%} of a pet's monthly cost. The range on money raised covers random variation", "between simulated months only, not uncertainty about the assumptions.", "", "![Policy comparison](policies.png)", ""]
    out += ["## How many donors could we afford to lose?", ""]
    out += [f"- The fund still meets more need than popular-first until **{as_text(ours_limit)}** of donors walk away because of it.", f"- Equal split beats the fund only if fewer than **{as_text(equal_limit)}** of donors leave because they can't choose a pet.", "", "Neither number has been measured with real people yet.", ""]
    out += ["## What does the wait-time model add?", "", "When money is short (80 visitors), the fund pays the longest predicted wait first:", ""]
    out += ["| Prediction quality (correlation) | Longest-waiting pets reaching basic care |", "|---|---|"]
    out += [f"| {k} | {done[('skill', k)][OURS]['long_wait_care'].mean():.0%} |" for k in (0.0, 0.3, 0.5, 0.7, 0.9)]
    known, guess = (done[("payout", n)][n] for n in ("month_end", "forecast"))
    out += ["", "## Pay at month end, or predict gaps in advance?", ""]
    out += [f"Paying once the month's gaps are known meets {known['need_met'].mean():.0%} of need, against {guess['need_met'].mean():.0%} when gaps are guessed", "in advance (with an assumed 0.5 correlation). Predicting who will be missed isn't needed.", ""]
    out += ["## Does it hold if the assumptions are wrong?", "", "Pets reaching basic care:", "", "| Changed assumption | Popular first | Popular first + fund | Equal split |", "|---|---|---|---|"]
    for (kind, *rest), r in done.items():
        if kind == "check":
            out.append(f"| {rest[0]} | " + " | ".join(f"{r[n]['basic_care'].mean():.0%}" for n in (POPULAR, OURS, EQUAL)) + " |")
    out += ["", "## Limits", "", "- Survey amounts are yearly totals per charity, used as a stand-in for the spread of single gifts. If real single gifts", "  are more even, less money overflows into the fund and the gain is smaller (see \"Fewer very large gifts\").", "- Without a fund, money above a pet's monthly need isn't lost; it could cover later months. This one-month model", "  doesn't count that.", "- Equal split is shown at its best: it assumes nobody minds losing the choice of pet.", ""]
    (ROOT / "reports" / "policies.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    draw(main_runs)


def draw(runs) -> None:
    from everypaw.charts import BLUE, MUTED, plt

    names = list(runs)[::-1]
    colours = [BLUE if "fund" in n else MUTED for n in names]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    panels = (("basic_care", "Pets reaching basic care", lambda v: f"{v:.0%}"), ("raised", "Money raised per month", lambda v: f"RM {v:,.0f}"))
    for ax, (key, title, fmt) in zip(axes, panels):
        values = [runs[n][key].mean() for n in names]
        bars = ax.barh(names, values, color=colours, height=0.6)
        ax.bar_label(bars, labels=[fmt(v) for v in values], padding=4)
        ax.set_title(title, loc="left", fontweight="bold")
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(0, max(values) * 1.2)
    fig.text(0.01, -0.03, "Simulated months. Blue = with the shared fund. Equal split assumes nobody minds losing the choice of pet.", color="#666666", fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT / "reports" / "policies.png")


if __name__ == "__main__":
    main()
