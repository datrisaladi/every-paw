"""Estimate what the site costs for every 1,000 people who visit in a month, and write reports/costs.md.

Prices were read from the pages in SOURCES on the date in CHECKED. Change them here if they change there.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKED = "25 December 2026"

VISITORS = 1000
GIFT = 30.0  # RM, the typical gift assumed in simulator.py
BOWL = 25.0  # RM, 25% of the assumed RM 100 monthly need
GIVING_RATES = {"Low": 0.005, "Middle": 0.016, "High": 0.03}  # middle: M+R Benchmarks; low and high: our guesses

TOP_UP = 5.0  # RM each donor adds for running costs in our proposal

BANK_FEE = 1.25  # RM for each online banking (FPX) gift, Billplz free plan
WALLET_FEE = 0.015  # share of an e-wallet or DuitNow QR gift
CARD_FEE = 0.018  # share of a gift from a Malaysian card
PAYOUT_FEE = 1.25  # RM for each transfer to a rescuer or shelter
SERVER = 20.80  # RM a month: Cloudflare's US$5 plan at US$1 = RM 4.159 (24 December 2026)
FREE_TRAFFIC = 100e9  # bytes a month on GitHub Pages

SOURCES = """- Payment and payout fees: [Billplz pricing](https://main.billplz.com/pricing), free Basic plan. The page doesn't mention tax.
- Middle giving rate: [M+R Benchmarks 2026](https://mrbenchmarks.com/website-performance/). It says 1.6% of visitors gave.
- Free hosting: [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
  (100 GB a month, a soft limit) and [Cloudflare static assets](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/)
  ("free and unlimited" requests).
- Small server: [Cloudflare Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), US$5 a month at least.
- Exchange rate: [Frankfurter](https://api.frankfurter.dev/v1/latest?from=USD&to=MYR), US$1 = RM 4.159."""


def month(rate: float) -> dict[str, float]:
    """One month for VISITORS people, with every gift paid by online banking, the most expensive way for small gifts."""
    givers = round(VISITORS * rate)
    raised = givers * GIFT
    bank = givers * BANK_FEE
    # Each bowl is assumed to go to a different rescuer, so each one needs its own transfer.
    payouts = int((raised - bank - SERVER) // (BOWL + PAYOUT_FEE)) * PAYOUT_FEE
    left = raised - bank - payouts - SERVER
    # Our proposal: each donor adds TOP_UP for running costs, so pets get all of the gifts.
    margin = givers * TOP_UP - bank - int(raised // BOWL) * PAYOUT_FEE - SERVER
    return {"givers": givers, "raised": raised, "bank": bank, "payouts": payouts, "left": left, "margin": margin}


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(line) + " |" for line in [header, *rows]]
    return "\n".join([lines[0], "|---" * len(header) + "|", *lines[1:]])


def fee_cell(gift: float, fee: float) -> str:
    fee += 1e-9  # so that half a sen rounds up
    return f"RM {fee:.2f} ({fee / gift:.1%})"


def main() -> None:
    page = sum(f.stat().st_size for f in (ROOT / "web").rglob("*") if f.is_file())
    visits = FREE_TRAFFIC / page
    months = {name: month(rate) for name, rate in GIVING_RATES.items()}
    row = lambda label, key, sign="": [label, *[f"{sign or '-' * (m[key] < 0)}RM {abs(m[key]):,.2f}" for m in months.values()]]
    same = lambda label, value: [label, *[value] * len(months)]

    costs = table(
        ["For 1,000 visitors a month", *[f"{n}: {r:.1%} give" for n, r in GIVING_RATES.items()]],
        [
            ["People who give", *[f"{m['givers']}" for m in months.values()]],
            row("Gifts of RM 30", "raised"),
            row("Fees for taking gifts by bank transfer", "bank", "-"),
            row("Fees for paying rescuers, one transfer per bowl", "payouts", "-"),
            same("Running the model", "RM 0"),
            same("Hosting the demo", "RM 0"),
            same("Small server a real version may need", f"-RM {SERVER:.2f}"),
            row("**Left for pets**", "left"),
            row(f"Left after costs, if each donor adds RM {TOP_UP:.0f} and pets get all of the gifts", "margin"),
        ],
    )
    fees = table(
        ["Gift", "Online banking", "E-wallet or DuitNow QR", "Malaysian card"],
        [
            [f"RM {g}", *[fee_cell(g, fee) for fee in (BANK_FEE, g * WALLET_FEE, g * CARD_FEE)]]
            for g in (5, 10, 30, 50, 100)
        ],
    )
    middle = GIVING_RATES["Middle"]
    text = f"""# What does it cost to run?

**These are examples, not a forecast.** No real gifts have been taken. Prices checked on {CHECKED}.

{costs}

- **Visitors** are people who open the site in a month. We assume each donor gives once.
- **Giving rates:** the middle one is a benchmark. The low and high ones are our guesses.
- **RM 30** is the project's assumption for a typical gift, not a measured one.
- **Paying rescuers** costs RM {PAYOUT_FEE:.2f} a transfer. We assume each RM {BOWL:.0f} bowl goes to a different rescuer.
  Many rescuers post more than one pet, and one transfer for all of them would cost less.
- **The server** costs the same for the whole site, so its share shrinks as more people visit.
- **The last row** is our proposal: the donor sees and pays RM {TOP_UP:.0f} on top of a RM {GIFT:.0f} gift. It covers its own costs
  from about 10 gifts a month. We haven't tested whether it puts donors off.
- **Staff time** to check rescuers and payouts isn't included. It may be the largest real cost.

## Small gifts lose more to fees

{fees}

Online banking has a flat fee, so it takes a quarter of a RM 5 gift. A real version should offer an e-wallet or DuitNow QR
first for small gifts. Billplz asks for a separate application for those.

## Why the model and the demo cost nothing per visitor

The model runs in the visitor's browser, so no server does any work. The whole site is {page / 1e6:.2f} MB before compression.
GitHub Pages allows about 100 GB a month, or roughly {visits / 1e6:.1f} million full loads. That is plenty for a demo. GitHub
doesn't allow Pages to be used mainly for commercial transactions, and says not to send card numbers through it, so a
real version needs another host.

## How many visitors would the rule need?

`policies.md` compares rules by the number of donors for every 100 pets. If {middle:.1%} of visitors give, 10 donors take about
{10 / middle:,.0f} visitors a month for every 100 pets, and 35 donors take about {35 / middle:,.0f}.

## Sources

{SOURCES}

The M+R study covers established nonprofits with larger gifts (US$88 on average on mobile and US$168 on desktop). A new site
in Malaysia could do much worse.
"""
    out = ROOT / "reports" / "costs.md"
    out.write_text(text, encoding="utf-8")
    print(f"Saved {out}. Site: {page:,} bytes")


if __name__ == "__main__":
    main()
