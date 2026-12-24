# Which way of sharing donations works best?

**Simulated results.** Only the spread of gift sizes comes from real donors. Pets, visitors and how
donors choose are assumptions (see `Settings` in `src/everypaw/simulator.py`).

| Policy | Raised per month | Pets with nothing | Pets reaching basic care | Longest-waiting pets reaching basic care | Total need met |
|---|---|---|---|---|---|
| Popular first | RM 12,192 ± 256 | 66% | 31% | 14% | 28% |
| Longest wait first | RM 8,047 ± 218 | 74% | 22% | 37% | 19% |
| Equal split | RM 14,171 ± 280 | 0% | 100% | 100% | 64% |
| Popular first + fund | RM 12,192 ± 256 | 1% | 99% | 100% | 57% |
| Longest wait first + fund | RM 8,047 ± 218 | 11% | 88% | 96% | 38% |
| Popular first + fund + 10% | RM 12,300 ± 261 | 0% | 100% | 100% | 58% |

Basic care means at least 25% of a pet's monthly cost. The range on money raised covers random variation
between simulated months only, not uncertainty about the assumptions.

![Policy comparison](policies.png)

## How many donors could we afford to lose?

- The fund still meets more need than popular-first until **55%** of donors walk away because of it.
- Equal split beats the fund only if fewer than **13%** of donors leave because they can't choose a pet.

Neither number has been measured with real people yet.

## What does the wait-time model add?

When money is short (80 visitors), the fund pays the longest predicted wait first:

| Prediction quality (correlation) | Longest-waiting pets reaching basic care |
|---|---|
| 0.0 | 56% |
| 0.3 | 67% |
| 0.5 | 75% |
| 0.7 | 84% |
| 0.9 | 93% |

## Pay at month end, or predict gaps in advance?

Paying once the month's gaps are known meets 58% of need, against 52% when gaps are guessed
in advance (with an assumed 0.5 correlation). Predicting who will be missed isn't needed.

## Does it hold if the assumptions are wrong?

Pets reaching basic care:

| Changed assumption | Popular first | Popular first + fund | Equal split |
|---|---|---|---|
| Few visitors (80) | 14% | 63% | 54% |
| Many visitors (400) | 50% | 100% | 100% |
| Page looks don't affect giving | 25% | 95% | 95% |
| Page looks matter twice as much | 35% | 100% | 100% |
| Donors care less about looks | 31% | 100% | 100% |
| Donors care more about looks | 30% | 99% | 100% |
| Donors look at few pets | 29% | 100% | 100% |
| Donors look at many pets | 32% | 99% | 99% |
| Small gifts (RM 12) | 19% | 52% | 63% |
| No link between looks and wait | 31% | 100% | 100% |
| Fewer very large gifts | 27% | 45% | 81% |

## Limits

- Survey amounts are yearly totals per charity, used as a stand-in for the spread of single gifts. If real single gifts
  are more even, less money overflows into the fund and the gain is smaller (see "Fewer very large gifts").
- Without a fund, money above a pet's monthly need isn't lost; it could cover later months. This one-month model
  doesn't count that.
- Equal split is shown at its best: it assumes nobody minds losing the choice of pet.
