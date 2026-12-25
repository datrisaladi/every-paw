# Data

Nothing in `data/raw/` is committed to git.

| Dataset | Used for | How to get it | Terms |
|---|---|---|---|
| PetFinder.my listings and photo scores | Wait-time model, simulator | Join the [hackathon](https://www.kaggle.com/competitions/petfinder-ai-fur-good), then `python scripts/get_pet_data.py` | The files must not be shared outside the competition. The organiser allows trained models and small credited examples in a public demo. |
| KDD Cup 1998 charity gifts | How uneven gift sizes are | `python scripts/get_charity_data.py` (36 MB) | [CC BY 4.0 on UCI](https://doi.org/10.24432/C5401H). Credit Parsa, I. (1998). |

Two small files made from the charity gifts are included. The website and the Kaggle
notebook use the first one. `compare_policies.py` still needs the full download:

- `gift_sizes.csv`: how many real gifts there were of each size. Sizes given by fewer than 10 people are left out.
- `made_up_donors.csv`: 5,000 donors who don't exist but follow the same patterns. See [how donors give](../reports/donors.md).

The original 1998 notes ask people who use the charity data to tell the contacts named there about their results, and
not to name the charity in teaching material. We don't name it.
