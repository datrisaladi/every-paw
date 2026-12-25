"""Load PetFinder.my adoption records and turn each listing into model features."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ADOPTION = ROOT / "data/raw/kagglehub/competitions/petfinder-ai-fur-good/petfinder-adoption-prediction"

# AdoptionSpeed: 0 same day, 1 within a week, 2 within a month, 3 within 3 months, 4 not within 100 days.
LONG_WAIT = 4
MIXED_BREED = 307

NUMERIC = [
    "age_months", "photos", "videos", "fee", "quantity", "size", "fur_length",
    "description_words", "has_name", "is_mixed", "colours",
]  # fmt: skip
CATEGORICAL = ["type", "breed", "gender", "colour", "vaccinated", "dewormed", "sterilized", "health", "state"]
# A rescuer could change these in a minute to look needier (for example by deleting photos), so the
# model that decides who the fund helps first doesn't use them.
EASY_TO_CHANGE = ["photos", "videos", "fee", "description_words", "has_name"]
SAFE_NUMERIC = [c for c in NUMERIC if c not in EASY_TO_CHANGE]
REQUIRED = [
    "PetID", "RescuerID", "AdoptionSpeed", "Type", "Name", "Age", "Breed1", "Breed2", "Gender", "Color1",
    "Color2", "Color3", "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized", "Health",
    "Quantity", "Fee", "State", "VideoAmt", "PhotoAmt", "Description",
]  # fmt: skip


def load_listings(folder: Path = ADOPTION) -> pd.DataFrame:
    path = next(folder.rglob("train.csv"), None) if folder.exists() else None
    if path is None:
        raise FileNotFoundError(f"No train.csv in {folder}. Run: python scripts/get_pet_data.py")
    listings = pd.read_csv(path)
    check_listings(listings)
    return listings


def check_listings(listings: pd.DataFrame) -> None:
    """Stop early with a clear message if the file isn't what the model expects."""
    missing = [c for c in REQUIRED if c not in listings]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    if listings["PetID"].duplicated().any():
        raise ValueError("The same PetID appears more than once")
    if not listings["AdoptionSpeed"].isin(range(5)).all():
        raise ValueError("AdoptionSpeed must be 0 to 4")


def make_features(listings: pd.DataFrame) -> pd.DataFrame:
    """Features a rescuer knows when posting. PetID, RescuerID and the outcome are left out on purpose."""
    name = listings["Name"].fillna("").str.strip().str.lower()
    single_breed = listings["Breed2"].fillna(0).eq(0) & listings["Breed1"].ne(MIXED_BREED)
    return pd.DataFrame(
        {
            "age_months": listings["Age"],
            "photos": listings["PhotoAmt"],
            "videos": listings["VideoAmt"],
            "fee": listings["Fee"],
            "quantity": listings["Quantity"],
            "size": listings["MaturitySize"],
            "fur_length": listings["FurLength"],
            "description_words": listings["Description"].fillna("").str.split().str.len(),
            "has_name": ~name.str.contains(r"^$|no name|unnamed|^none", regex=True),
            "is_mixed": ~single_breed,
            "colours": (listings[["Color1", "Color2", "Color3"]] > 0).sum(axis=1),
            "type": listings["Type"],
            "breed": listings["Breed1"],
            "gender": listings["Gender"],
            "colour": listings["Color1"],
            "vaccinated": listings["Vaccinated"],
            "dewormed": listings["Dewormed"],
            "sterilized": listings["Sterilized"],
            "health": listings["Health"],
            "state": listings["State"],
        }
    ).astype({c: float for c in NUMERIC})


def fake_listings(n: int = 1200, seed: int = 0) -> pd.DataFrame:
    """Made-up listings with the same columns, for tests only. Older pets with few photos wait longer."""
    rng = np.random.default_rng(seed)
    age = np.round(rng.exponential(12, n))
    photos = rng.poisson(3, n)
    score = 0.05 * age - 0.4 * photos + rng.normal(0, 1, n)
    speed = np.searchsorted(np.quantile(score, [0.03, 0.24, 0.5, 0.72]), score)
    return pd.DataFrame(
        {
            "PetID": [f"pet{i}" for i in range(n)],
            "RescuerID": [f"rescuer{i}" for i in rng.integers(0, max(n // 4, 1), n)],
            "AdoptionSpeed": speed,
            "Type": rng.integers(1, 3, n),
            "Name": rng.choice(["Bruno", "Milo", "No Name", None], n),
            "Age": age.astype(int),
            "Breed1": rng.choice([MIXED_BREED, 266, 265, 20], n),
            "Breed2": rng.choice([0, 0, MIXED_BREED], n),
            "Gender": rng.integers(1, 4, n),
            "Color1": rng.integers(1, 8, n),
            "Color2": rng.choice([0, 2, 7], n),
            "Color3": rng.choice([0, 0, 7], n),
            "MaturitySize": rng.integers(1, 5, n),
            "FurLength": rng.integers(1, 4, n),
            "Vaccinated": rng.integers(1, 4, n),
            "Dewormed": rng.integers(1, 4, n),
            "Sterilized": rng.integers(1, 4, n),
            "Health": rng.choice([1, 1, 1, 2, 3], n),
            "Quantity": rng.choice([1, 1, 1, 4], n),
            "Fee": rng.choice([0, 0, 50, 200], n),
            "State": rng.choice([41326, 41401, 41336], n),
            "VideoAmt": rng.choice([0, 0, 0, 1], n),
            "PhotoAmt": photos.astype(float),
            "Description": rng.choice(["Friendly dog, needs a home", "Playful kitten", None], n),
        }
    )
