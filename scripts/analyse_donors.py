"""Study how real donors give, then make donors that follow the same patterns.

Writes reports/donors.md, reports/donors.png, data/gift_sizes.csv and data/made_up_donors.csv.
"""

import sys
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from everypaw.charts import BLUE, ORANGE, plt
from everypaw.donors import GIFT_SIZES, MADE_UP, donor_table, load_gifts, make_donors, top_share

EDGES = [0, 10, 15, 20, 25, 50, np.inf]
LABELS = ["Under $10", "$10-14", "$15-19", "$20-24", "$25-49", "$50+"]
N_MADE_UP = 5000


def draw(usd: np.ndarray) -> None:
    bucket = np.digitize(usd, EDGES[1:-1])
    gifts = np.bincount(bucket, minlength=6) / len(usd)
    money = np.bincount(bucket, weights=usd, minlength=6) / usd.sum()
    fig, ax = plt.subplots(figsize=(8, 4))
    x, width = np.arange(6), 0.36
    for offset, values, colour, name in ((-0.19, gifts, BLUE, "Share of gifts"), (0.19, money, ORANGE, "Share of money")):
        bars = ax.bar(x + offset, values * 100, width, color=colour, label=name)
        ax.bar_label(bars, labels=[f"{v:.0%}" for v in values], padding=2, fontsize=9)
    ax.set_xticks(x, LABELS)
    ax.set_yticks([])
    ax.spines["bottom"].set_visible(True)
    ax.legend(frameon=False, loc="upper right")
    ax.set_ylim(0, 100 * max(gifts.max(), money.max()) * 1.2)
    ax.set_title("Most gifts are small, and big ones are rare", loc="left", fontweight="bold")
    ax.set_xlabel("Size of a single gift (US dollars, 1994-96)")
    fig.savefig(ROOT / "reports" / "donors.png")
    plt.close(fig)


def describe(donors) -> list[str]:
    usual = donors["usual_usd"]
    return [
        f"{len(donors):,}", f"{donors['gifts'].mean():.2f}", f"${usual.median():.0f}", f"${usual.quantile(0.9):.0f}",
        f"${usual.quantile(0.99):.0f}", f"{donors['gifts'].corr(usual, method='spearman'):.2f}",
        f"{top_share(donors['gifts'] * usual):.0%}",
    ]  # fmt: skip


def main() -> None:
    gifts = load_gifts()
    usd, real = gifts["usd"].to_numpy(), donor_table(gifts)
    draw(usd)
    people = gifts.groupby("usd")["donor"].nunique()  # leave out amounts that fewer than 10 people gave
    sizes = gifts["usd"].value_counts().sort_index()[people >= 10]
    sizes.rename_axis("usd").rename("gifts").to_csv(GIFT_SIZES, lineterminator="\n")

    # Fair check: build from one half of the real donors, compare with the other half.
    order = np.random.default_rng(1).permutation(len(real))
    build, check = real.iloc[order[: len(real) // 2]], real.iloc[order[len(real) // 2 :]]
    trial = make_donors(build, N_MADE_UP, seed=0)
    gap = {c: ks_2samp(trial[c], check[c]).statistic for c in real}

    made_up = make_donors(real, N_MADE_UP, seed=0)
    made_up["gifts"] = made_up["gifts"].astype(int)
    made_up.to_csv(MADE_UP, index=False, lineterminator="\n")

    q = np.quantile(usd, [0.25, 0.5, 0.75, 0.99])
    rows = [("Donors", f"{len(real):,}"), ("Gifts", f"{len(usd):,}"), ("Typical (median) gift", f"${q[1]:.0f}")]
    rows += [("Middle half of gifts", f"${q[0]:.0f} to ${q[2]:.0f}"), ("99% of gifts are at or below", f"${q[3]:.0f}")]
    rows += [("Share of money from the largest 10% of gifts", f"{top_share(usd):.0%}")]
    rows += [("Donors with more than one gift in the two years", f"{(real['gifts'] > 1).mean():.0%}")]
    out = ["# How real donors give", "", "| Measure | Result |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rows]
    out += ["", "![Gifts and money by gift size](donors.png)", "", "People who give more often tend to give smaller amounts.", ""]
    out += ["## Made-up donors that follow the same patterns", ""]
    out += [f"`data/made_up_donors.csv` holds {N_MADE_UP:,} donors who don't exist. They let anyone try this project without downloading", "the original file. To check the method, we built donors from half of the real ones and compared them with the other half:", ""]
    out += ["| | Donors | Gifts each | Median usual gift | 90% are at or below | 99% are at or below | Link between how often and how much | Money from the top 10% of donors |", "|---|---|---|---|---|---|---|---|"]
    out += [f"| Real (other half) | {' | '.join(describe(check))} |", f"| Made up | {' | '.join(describe(trial))} |"]
    out += ["", f"The largest gap between the two spreads is {gap['usual_usd']:.1%} for the usual gift and {gap['gifts']:.1%} for the number of gifts. Values shared by", "fewer than 10 real donors are left out, so the made-up group has no very large givers. Made-up donors add no new facts.", ""]
    out += ["## Limits", "", f"- `data/gift_sizes.csv` counts the real gifts of each size. It leaves out sizes given by fewer than 10 people ({1 - sizes.sum() / len(usd):.1%} of gifts).", "- These are gifts sent by post to a US veterans charity in 1994-96. They weren't for pets, online or in Malaysia. We use", "  only how uneven the gifts are, not the dollar amounts.", "- Everyone in the file had given before and then stopped for at least a year, so it can't tell us how many people give again.", ""]
    out += ["Source: Parsa, I. (1998), [KDD Cup 1998](https://doi.org/10.24432/C5401H), UCI Machine Learning Repository, CC BY 4.0.", "Changes: we kept gift amounts only, summarised them per donor and generated new donors from those summaries.", ""]
    text = "\n".join(out)
    (ROOT / "reports" / "donors.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
