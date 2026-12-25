# How real donors give

| Measure | Result |
|---|---|
| Donors | 94,069 |
| Gifts | 278,060 |
| Typical (median) gift | $11 |
| Middle half of gifts | $8 to $17 |
| 99% of gifts are at or below | $50 |
| Share of money from the largest 10% of gifts | 25% |
| Donors with more than one gift in the two years | 75% |

![Gifts and money by gift size](donors.png)

People who give more often tend to give smaller amounts.

## Made-up donors that follow the same patterns

`data/made_up_donors.csv` holds 5,000 donors who don't exist. They let anyone try this project without downloading
the original file. To check the method, we built donors from half of the real ones and compared them with the other half:

| | Donors | Gifts each | Median usual gift | 90% are at or below | 99% are at or below | Link between how often and how much | Money from the top 10% of donors |
|---|---|---|---|---|---|---|---|
| Real (other half) | 47,035 | 2.96 | $15 | $25 | $50 | -0.57 | 26% |
| Made up | 5,000 | 2.95 | $15 | $25 | $50 | -0.55 | 23% |

The largest gap between the two spreads is 1.2% for the usual gift and 0.8% for the number of gifts. Values shared by
fewer than 10 real donors are left out, so the made-up group has no very large givers. Made-up donors add no new facts.

## Limits

- `data/gift_sizes.csv` counts the real gifts of each size. It leaves out sizes given by fewer than 10 people (0.2% of gifts).
- These are gifts sent by post to a US veterans charity in 1994-96. They weren't for pets, online or in Malaysia. We use
  only how uneven the gifts are, not the dollar amounts.
- Everyone in the file had given before and then stopped for at least a year, so it can't tell us how many people give again.

Source: Parsa, I. (1998), [KDD Cup 1998](https://doi.org/10.24432/C5401H), UCI Machine Learning Repository, CC BY 4.0.
Changes: we kept gift amounts only, summarised them per donor and generated new donors from those summaries.
