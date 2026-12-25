"""Simulate one month of donations and compare rules for sharing the money.

A month starts with newly listed pets. Real data decides how long each pet waits, what the model
predicted for it, and how uneven gifts are. How donors choose a pet is an assumption, listed in
`Settings`. No rule is assumed to attract more donors than another, so differences come only from
where the money goes and from donors who leave when they can't give to the pet they wanted.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import norm

DAYS = 30


@dataclass(frozen=True)
class Settings:
    pets: int = 200
    donors_per_100: float = 35.0  # people ready to give this month, for every 100 pets
    appeal_pull: float = 1.0  # how strongly donors prefer appealing pets
    attention: float = 15.0  # pets further down the page than this are rarely seen
    median_gift: float = 30.0  # RM, typical gift
    median_need: float = 100.0  # RM, typical monthly care cost for one pet
    basic: float = 0.25  # one bowl: the share of monthly need that counts as basic care
    appeal_wait_corr: float = -0.4  # appealing pets tend to wait less
    leave: float = 0.0  # share of donors who leave when they can't give to the pet they wanted
    fixed_favourite: bool = False  # donors arrive wanting a pet from the usual page, even if it has already eaten
    page_pull: float = 0.0  # how much a page with less appealing pets on top puts donors off
    keep: float = 0.0  # share of donors who ask for all of their gift to stay with their pet
    queue: str = "model"  # who the fund pays first: model | rule | random | perfect
    cheats: float = 0.0  # share of pets whose photos are deleted to move up the simple rule's line


@dataclass(frozen=True)
class Policy:
    choose: bool = True  # donors pick a pet
    hungry_first: bool = False  # the page shows pets without basic care first
    fund: bool = True  # money above the limit below is shared at month end
    stay_open: bool = False  # donors may pick a pet that has reached its limit; the gift goes to the fund
    one_bowl_each: bool = False  # the limit is one bowl until every pet has one, then the full need


POLICIES = {
    "No fund": Policy(fund=False),
    "No fund, hungry pets shown first": Policy(fund=False, hungry_first=True),
    "Share leftovers": Policy(),
    "Full pets stay open": Policy(stay_open=True),
    "No seconds until everyone has eaten": Policy(hungry_first=True, one_bowl_each=True),
    "Donors can't choose": Policy(choose=False),
}


def make_month(s: Settings, gifts, gift_chance, listings: pd.DataFrame, rng: np.random.Generator) -> dict:
    """Draw the pets and donors once, so every rule faces exactly the same month.

    `listings` has one row per real pet: speed (0 to 4), rule and model (predicted chance of a long wait).
    """
    drawn = listings.iloc[rng.choice(len(listings), s.pets, replace=False)]
    speed = drawn["speed"].to_numpy()
    rank = np.empty(s.pets)
    rank[np.lexsort((rng.random(s.pets), speed))] = np.arange(s.pets)
    wait = norm.ppf((rank + 0.5) / s.pets)  # waits on the same bell-curve scale as appeal
    c = s.appeal_wait_corr
    appeal = c * wait + np.sqrt(1 - c**2) * rng.standard_normal(s.pets)
    # Adopted the same day, within a week, within a month, or still waiting when the month ends.
    first, last = np.array([0, 1, 8, 31, 31])[speed], np.array([1, 8, 31, 32, 32])[speed]
    predicted = {"random": rng.random(s.pets), "perfect": wait, "rule": drawn["rule"].to_numpy(), "model": drawn["model"].to_numpy()}
    cheating = rng.random(s.pets) < s.cheats
    if cheating.any():  # our model ignores photos, so only the rule can be fooled this way
        predicted["rule"] = np.where(cheating, drawn["rule_photos_deleted"], predicted["rule"])

    order = np.argsort(-appeal)  # most appealing first, which is also the usual page order
    donors = rng.poisson(s.donors_per_100 * s.pets / 100)
    return {
        "appeal": appeal[order],
        "leaves_on": rng.uniform(first, last)[order],
        "still_waiting": (speed >= 3)[order],
        "long_wait": (speed == 4)[order],
        "priority": predicted[s.queue][order],
        "need": s.median_need * np.exp(0.35 * rng.standard_normal(s.pets)),
        "day": np.sort(rng.uniform(0, DAYS, donors)),
        "gift": s.median_gift * rng.choice(gifts, size=donors, p=gift_chance),
        "taste": rng.gumbel(size=(donors, s.pets)),
        "u_leave": rng.random(donors),
        "u_keep": rng.random(donors),
        "u_page": rng.random(donors),
    }


def run_month(s: Settings, p: Policy, m: dict, trace: list | None = None) -> dict:
    """Run one rule. `trace`, if given, collects (day, pet, amount to pet, amount to fund) for each gift."""
    need, got = m["need"], np.zeros(s.pets)
    fund = raised = to_chosen = 0.0
    for v, gift in enumerate(m["gift"]):
        if not p.choose:
            if m["u_leave"][v] >= s.leave:
                raised += gift
                fund += gift
            continue
        here = m["leaves_on"] > m["day"][v]
        hungry = here & (got < s.basic * need - 1e-9)
        limit = s.basic * need if p.one_bowl_each and hungry.any() else need
        can_take = here & (got < limit - 1e-9)
        if not can_take.any():
            continue

        top = hungry if p.hungry_first else here
        place = np.where(top, np.cumsum(top) - 1, top.sum() + np.cumsum(here & ~top) - 1)
        if s.page_pull and p.hungry_first:
            usual = _view(m["appeal"], np.where(here, np.cumsum(here) - 1, np.inf), s)
            if m["u_page"][v] >= np.exp(-s.page_pull * max(0.0, usual - _view(m["appeal"], np.where(here, place, np.inf), s))):
                continue
        if s.fixed_favourite and m["u_leave"][v] < s.leave:
            liked = np.where(here, s.appeal_pull * m["appeal"] - (np.cumsum(here) - 1) / s.attention + m["taste"][v], -np.inf)
            if not can_take[int(np.argmax(liked))]:
                continue
        wish = np.where(here, s.appeal_pull * m["appeal"] - place / s.attention + m["taste"][v], -np.inf)
        pet = int(np.argmax(wish))
        if not can_take[pet]:
            if m["u_leave"][v] < s.leave:
                continue
            if p.stay_open:
                raised += gift
                fund += gift
                if trace is not None:
                    trace.append((m["day"][v], pet, 0.0, gift))
                continue
            pet = int(np.argmax(np.where(can_take, wish, -np.inf)))

        raised += gift
        top_up = need if m["u_keep"][v] < s.keep else limit
        kept = min(gift, top_up[pet] - got[pet]) if p.fund else gift
        got[pet] += kept
        to_chosen += kept
        fund += gift - kept
        if trace is not None:
            trace.append((m["day"][v], pet, kept, gift - kept))

    paid, left = pay_fund(fund, got, need, m["priority"], m["still_waiting"], s.basic)
    if trace is not None:
        trace += [(DAYS, pet, amount, -amount) for pet, amount in enumerate(paid) if amount > 0]
    got = got + paid
    waiting, long_wait = m["still_waiting"], m["long_wait"]
    fed = got >= s.basic * need - 1e-9
    share = lambda x, of: float(x[of].mean()) if of.any() else np.nan
    return {
        "raised": raised,
        "left": left,
        "given": float(got.sum()),
        "nothing": share(got <= 0, waiting),
        "basic_care": share(fed, waiting),
        "long_wait_care": share(fed, long_wait),
        "need_met": float(np.minimum(got, need)[waiting].sum() / need[waiting].sum()) if waiting.any() else np.nan,
        "to_chosen": to_chosen / raised if raised else np.nan,
    }


def _view(appeal, place, s: Settings) -> float:
    """Average appeal of the page, counting pets near the top more."""
    seen = np.exp(-place / s.attention)
    return float(seen @ appeal / seen.sum())


def pay_fund(fund: float, got, need, priority, waiting, basic: float):
    """Month end, for pets still waiting: one bowl each, highest priority first, then share the rest by need.

    Returns what each pet gets and what is left for next month.
    """
    paid = np.zeros(len(need))
    for pet in np.argsort(-np.asarray(priority), kind="stable"):
        if waiting[pet]:
            paid[pet] = min(max(basic * need[pet] - got[pet], 0), fund)
            fund -= paid[pet]
    room = np.where(waiting, np.maximum(need - got - paid, 0), 0)
    if room.sum() > 0:
        extra = room * min(1.0, fund / room.sum())
        paid += extra
        fund -= extra.sum()
    return paid, max(fund, 0.0)


def compare(s: Settings, policies: dict[str, Policy], gifts, gift_chance, listings, months=200, seed=7):
    """Average every rule over the same simulated months. Returns {rule: {measure: array}}."""
    runs = {name: [] for name in policies}
    for child in np.random.SeedSequence(seed).spawn(months):
        month = make_month(s, gifts, gift_chance, listings, np.random.default_rng(child))
        for name, policy in policies.items():
            runs[name].append(run_month(s, policy, month))
    return {n: {k: np.array([r[k] for r in rs]) for k in rs[0]} for n, rs in runs.items()}
