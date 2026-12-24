"""Load the animal-donor survey and turn it into realistic gift sizes."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SURVEY = ROOT / "data" / "raw" / "faunalytics" / "animal_donors.csv"

INCOME = {1: "Under $25k", 2: "$25k-50k", 3: "$50k-75k", 4: "$75k-100k", 5: "$100k+"}


def load_pet_donors(path: Path = SURVEY) -> pd.DataFrame:
    """Return people who gave money to a pet charity, one row each, with clear column names."""
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run: python scripts/get_donor_data.py")
    raw = pd.read_csv(path, encoding="cp1252")
    raw = raw[(raw["orgs.pets"] == 1) & raw["total.animal.amount"].notna()]

    donors = pd.DataFrame(
        {
            "annual_usd": raw["total.animal.amount"].astype(float),
            # A few people typed 50 or 99 charities; cap them so they don't shrink the gift size.
            "charities": raw["number.animal.orgs"].clip(upper=20).astype(float),
            "recurring": raw["recurring"].eq(1),
            "online": raw["donation.method_online"].eq(1),
            "has_dog": raw["pets_3"].eq(1),
            "has_cat": raw["pets_2"].eq(1),
            "has_pet": raw["pets_1"].ne(1),
            "income": raw["income"].map(INCOME),
            "weight": raw["weightvec"].astype(float),
        }
    ).reset_index(drop=True)
    donors["per_charity_usd"] = donors["annual_usd"] / donors["charities"]
    return donors


def weighted_quantile(values, weights, q):
    """Quantile where each person counts according to their survey weight."""
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    order = np.argsort(values)
    values, weights = values[order], weights[order]
    position = (np.cumsum(weights) - 0.5 * weights) / weights.sum()
    return np.interp(q, position, values)


def weighted_share(flag, weights) -> float:
    return float(np.average(np.asarray(flag, float), weights=weights))


def top_share(values, weights, top: float = 0.1) -> float:
    """Share of all money given by the most generous `top` fraction of donors."""
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    order = np.argsort(-values)
    values, weights = values[order], weights[order]
    people = np.concatenate([[0], np.cumsum(weights) / weights.sum()])
    money = np.concatenate([[0], np.cumsum(values * weights) / (values * weights).sum()])
    return float(np.interp(top, people, money))


def gift_shape(donors: pd.DataFrame, cap_quantile: float = 0.99) -> tuple[np.ndarray, np.ndarray]:
    """Gift sizes relative to the typical (median) gift, plus sampling probabilities.

    The survey gives yearly totals in US dollars, not single gifts in ringgit, so we keep only the
    *shape* (how uneven giving is) and set the typical gift separately in the simulator.
    """
    value, weight = donors["per_charity_usd"].to_numpy(), donors["weight"].to_numpy()
    cap = weighted_quantile(value, weight, cap_quantile)
    shape = np.minimum(value, cap) / weighted_quantile(value, weight, 0.5)
    return shape, weight / weight.sum()
