# How well can we predict which pets wait longest?

A long wait means not adopted within 100 days. That happened to 28% of 14,993 listings from
5,595 rescuers.

The model decides which pets the shared fund helps first, so it must be hard to cheat. It ignores details a rescuer
could change in a minute to look needier: photos, videos, fee, name and description. The rule and the last row below
do use them, to show what that costs.

## Comparing models (cross-validation, 80% of the data)

| Model | AUC | Average precision | Brier error | Long-waiting pets found in the top quarter |
|---|---|---|---|---|
| Age and photo rule | 0.657 | 0.408 | 0.188 | 39% |
| Logistic regression | 0.680 | 0.454 | 0.184 | 43% |
| Boosted trees | 0.727 | 0.505 | 0.175 | 47% |
| Boosted trees, every detail | 0.743 | 0.530 | 0.170 | 48% |

## Final test: Boosted trees, on 1,102 unseen rescuers (2,996 pets)

| Model | AUC | Average precision | Brier error | Long-waiting pets found in the top quarter |
|---|---|---|---|---|
| Boosted trees | 0.745 | 0.530 | 0.170 | 50% |

95% range for AUC: 0.710 to 0.775. An AUC of 0.5 is guessing and 1.0 is perfect. Picking pets at random would
find 25% of long-waiting pets in the top quarter. Rank correlation with adoption speed: 0.38.

## Was that split lucky?

The same test on ten other ways of splitting the rescuers. These averages are the fairest numbers to quote.

| Model | Average AUC | Lowest to highest | Long-waiting pets found in the top quarter | AUC on pets still waiting after a month |
|---|---|---|---|---|
| Age and photo rule | 0.665 | 0.639 to 0.682 | 39% | 0.648 |
| Boosted trees | 0.735 | 0.704 to 0.762 | 47% | 0.687 |
| Boosted trees, every detail | 0.754 | 0.731 to 0.776 | 49% | 0.715 |

The last column matters most for the fund, which pays at month end. By then the easy cases have gone home, so the
job is harder.

## Do the percentages mean what they say?

| Pets | Predicted long wait | Actually waited |
|---|---|---|
| 600 | 10% | 7% |
| 599 | 16% | 18% |
| 599 | 23% | 22% |
| 599 | 36% | 36% |
| 599 | 54% | 57% |

## Does it work for every kind of pet?

| Group | Pets | AUC | Predicted | Actual |
|---|---|---|---|---|
| Cats | 1,319 | 0.711 | 27% | 28% |
| Dogs | 1,677 | 0.771 | 29% | 28% |
| Up to 3 months | 1,592 | 0.678 | 19% | 17% |
| 4 to 12 months | 828 | 0.665 | 38% | 40% |
| Over 1 year | 576 | 0.758 | 39% | 39% |

## Limits

- The records are historical, so the patterns may have changed since.
- Rescuers type in age and breed, which matter to the model, so someone could still lie about them.
- The model finds patterns, not causes.
- We only know that a pet waited more than 100 days, not how much longer.
