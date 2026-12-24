"""Describe how people who fund pet charities really give. Writes reports/donors.md and .png."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.charts import BLUE, ORANGE, plt
from everypaw.donors import load_pet_donors, top_share, weighted_quantile, weighted_share

EDGES = [0, 25, 50, 100, 250, 1000, np.inf]
LABELS = ["Under $25", "$25-49", "$50-99", "$100-249", "$250-999", "$1,000+"]


def main() -> None:
    d = load_pet_donors()
    w, amount = d["weight"], d["annual_usd"]
    bucket = np.digitize(amount, EDGES[1:-1])
    people = np.array([w[bucket == i].sum() for i in range(6)]) / w.sum()
    money = np.array([(amount * w)[bucket == i].sum() for i in range(6)]) / (amount * w).sum()

    fig, ax = plt.subplots(figsize=(8, 4))
    x, width = np.arange(6), 0.36
    for offset, values, colour, name in ((-0.19, people, BLUE, "Share of donors"), (0.19, money, ORANGE, "Share of money")):
        bars = ax.bar(x + offset, values * 100, width, color=colour, label=name)
        ax.bar_label(bars, labels=[f"{v:.0%}" for v in values], padding=2, fontsize=9)
    ax.set_xticks(x, LABELS)
    ax.set_yticks([])
    ax.spines["bottom"].set_visible(True)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("A few big donors give most of the money", loc="left", fontweight="bold")
    ax.set_xlabel("Given to animal charities in the past year")
    fig.savefig(ROOT / "reports" / "donors.png")

    q = weighted_quantile(amount, w, [0.25, 0.5, 0.75])
    rows = [("Pet-charity donors analysed", f"{len(d):,}")]
    rows += [("Typical (median) yearly giving to animals", f"${q[1]:,.0f}"), ("Middle half of donors", f"${q[0]:,.0f} to ${q[2]:,.0f}")]
    rows += [("Share of money from the top 10% of donors", f"{top_share(amount, w):.0%}")]
    for name, column in (("Have a regular donation set up", "recurring"), ("Gave online", "online"), ("Have a pet at home", "has_pet")):
        rows.append((name, f"{weighted_share(d[column], w):.0%}"))
    text = ["# How pet-charity donors give", "", "| Measure | Result |", "|---|---|"]
    text += [f"| {a} | {b} |" for a, b in rows]
    text += ["", "![Donors and money by yearly amount](donors.png)", ""]
    text += [
        "Source: Faunalytics donor survey (Anderson, 2019), US adults, survey weights applied. Amounts are",
        "yearly totals people remembered, not single gifts, and the donors are American, not Malaysian.",
        "",
    ]
    (ROOT / "reports" / "donors.md").write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text[:12]))


if __name__ == "__main__":
    main()
