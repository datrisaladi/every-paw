"""Real charity gifts from 1994-96, and made-up donors that follow the same patterns."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[2]
RECORDS = ROOT / "data" / "raw" / "charity_1998" / "cup98lrn.zip"
MADE_UP = ROOT / "data" / "made_up_donors.csv"
GIFT_SIZES = ROOT / "data" / "gift_sizes.csv"  # how many real gifts there were of each size
GIFT_COLUMNS = [f"RAMNT_{i}" for i in range(3, 25)]  # one column per mailing, June 1994 to June 1996


def load_gifts(path: Path = RECORDS) -> pd.DataFrame:
    """One row per gift: which donor (just a row number) and how many dollars."""
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run: python scripts/get_charity_data.py")
    wide = pd.read_csv(path, usecols=GIFT_COLUMNS).apply(pd.to_numeric, errors="coerce")
    amounts = wide.to_numpy()
    donor, mailing = np.nonzero(amounts > 0)
    return pd.DataFrame({"donor": donor, "usd": amounts[donor, mailing]})


def donor_table(gifts: pd.DataFrame) -> pd.DataFrame:
    """One row per donor: number of gifts in the two years, and their usual (median) gift."""
    return gifts.groupby("donor")["usd"].agg(gifts="size", usual_usd="median").reset_index(drop=True)


def make_donors(real: pd.DataFrame, n: int, seed: int = 0, min_people: int = 10) -> pd.DataFrame:
    """Made-up donors with the same mix of habits, and the same link between them, as real donors.

    1. Measure how the two habits move together (rank correlation).
    2. Draw pairs of bell-curve numbers with that link (a Gaussian copula).
    3. Swap each number for the real value at the same rank.
    Values shared by fewer than `min_people` real donors are dropped first, so no unusual person shows through.
    """
    common = real.copy()
    for column in real:
        common = common[common[column].map(common[column].value_counts()) >= min_people]
    link = 2 * np.sin(np.pi / 6 * common["gifts"].corr(common["usual_usd"], method="spearman"))
    rng = np.random.default_rng(seed)
    first = rng.standard_normal(n)
    second = link * first + np.sqrt(1 - link**2) * rng.standard_normal(n)
    return pd.DataFrame(
        {c: np.quantile(common[c], norm.cdf(z), method="inverted_cdf") for c, z in (("gifts", first), ("usual_usd", second))}
    )


def top_share(values, top: float = 0.1) -> float:
    """Share of all money given by the most generous `top` fraction."""
    ordered = np.sort(np.asarray(values, float))[::-1]
    people = np.arange(len(ordered) + 1) / len(ordered)
    return float(np.interp(top, people, np.concatenate([[0], np.cumsum(ordered) / ordered.sum()])))


def gift_shape(usd, weights=None) -> tuple[np.ndarray, np.ndarray]:
    """Gift sizes relative to the typical (median) gift, and how often each size turns up.

    The gifts are US dollars from the 1990s, so we keep only how uneven they are. The simulator sets
    the typical gift in ringgit separately.
    """
    counts = pd.Series(1.0 if weights is None else np.asarray(weights, float), index=np.asarray(usd, float)).groupby(level=0).sum()
    middle = counts.index[np.searchsorted(counts.cumsum(), counts.sum() / 2)]
    return (counts.index / middle).to_numpy(), (counts / counts.sum()).to_numpy()
