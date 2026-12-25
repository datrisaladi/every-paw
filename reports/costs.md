# What does it cost to run?

**These are examples, not a forecast.** No real gifts have been taken. Prices checked on 25 December 2026.

| For 1,000 visitors a month | Low: 0.5% give | Middle: 1.6% give | High: 3.0% give |
|---|---|---|---|
| People who give | 5 | 16 | 30 |
| Gifts of RM 30 | RM 150.00 | RM 480.00 | RM 900.00 |
| Fees for taking gifts by bank transfer | -RM 6.25 | -RM 20.00 | -RM 37.50 |
| Fees for paying rescuers, one transfer per bowl | -RM 5.00 | -RM 20.00 | -RM 40.00 |
| Running the model | RM 0 | RM 0 | RM 0 |
| Hosting the demo | RM 0 | RM 0 | RM 0 |
| Small server a real version may need | -RM 20.80 | -RM 20.80 | -RM 20.80 |
| **Left for pets** | RM 117.95 | RM 419.20 | RM 801.70 |
| Left after costs, if each donor adds RM 5 and pets get all of the gifts | -RM 9.55 | RM 15.45 | RM 46.70 |

- **Visitors** are people who open the site in a month. We assume each donor gives once.
- **Giving rates:** the middle one is a benchmark. The low and high ones are our guesses.
- **RM 30** is the project's assumption for a typical gift, not a measured one.
- **Paying rescuers** costs RM 1.25 a transfer. We assume each RM 25 bowl goes to a different rescuer.
  Many rescuers post more than one pet, and one transfer for all of them would cost less.
- **The server** costs the same for the whole site, so its share shrinks as more people visit.
- **The last row** is our proposal: the donor sees and pays RM 5 on top of a RM 30 gift. It covers its own costs
  from about 10 gifts a month. We haven't tested whether it puts donors off.
- **Staff time** to check rescuers and payouts isn't included. It may be the largest real cost.

## Small gifts lose more to fees

| Gift | Online banking | E-wallet or DuitNow QR | Malaysian card |
|---|---|---|---|
| RM 5 | RM 1.25 (25.0%) | RM 0.08 (1.5%) | RM 0.09 (1.8%) |
| RM 10 | RM 1.25 (12.5%) | RM 0.15 (1.5%) | RM 0.18 (1.8%) |
| RM 30 | RM 1.25 (4.2%) | RM 0.45 (1.5%) | RM 0.54 (1.8%) |
| RM 50 | RM 1.25 (2.5%) | RM 0.75 (1.5%) | RM 0.90 (1.8%) |
| RM 100 | RM 1.25 (1.3%) | RM 1.50 (1.5%) | RM 1.80 (1.8%) |

Online banking has a flat fee, so it takes a quarter of a RM 5 gift. A real version should offer an e-wallet or DuitNow QR
first for small gifts. Billplz asks for a separate application for those.

## Why the model and the demo cost nothing per visitor

The model runs in the visitor's browser, so no server does any work. The whole site is 0.16 MB before compression.
GitHub Pages allows about 100 GB a month, or roughly 0.6 million full loads. That is plenty for a demo. GitHub
doesn't allow Pages to be used mainly for commercial transactions, and says not to send card numbers through it, so a
real version needs another host.

## How many visitors would the rule need?

`policies.md` compares rules by the number of donors for every 100 pets. If 1.6% of visitors give, 10 donors take about
625 visitors a month for every 100 pets, and 35 donors take about 2,188.

## Sources

- Payment and payout fees: [Billplz pricing](https://main.billplz.com/pricing), free Basic plan. The page doesn't mention tax.
- Middle giving rate: [M+R Benchmarks 2026](https://mrbenchmarks.com/website-performance/). It says 1.6% of visitors gave.
- Free hosting: [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
  (100 GB a month, a soft limit) and [Cloudflare static assets](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/)
  ("free and unlimited" requests).
- Small server: [Cloudflare Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), US$5 a month at least.
- Exchange rate: [Frankfurter](https://api.frankfurter.dev/v1/latest?from=USD&to=MYR), US$1 = RM 4.159.

The M+R study covers established nonprofits with larger gifts (US$88 on average on mobile and US$168 on desktop). A new site
in Malaysia could do much worse.
