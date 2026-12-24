"""Simulate one month of donations and compare ways of sharing the money.

Only the unevenness of gift sizes comes from real data (the donor survey). Everything about how
donors pick a pet is an assumption, listed in `Settings`, so results are comparisons between
policies under stated assumptions, not forecasts of money raised.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Settings:
    pets: int = 200
    visitors: int = 220  # people who might give this month
    base_give: float = 0.6  # chance a visitor gives on an average page
    page_pull: float = 0.25  # how much an appealing page raises that chance
    appeal_pull: float = 1.0  # how strongly donors prefer appealing pets
    attention: float = 15.0  # pets further down the page than this are rarely seen
    median_gift: float = 30.0  # RM, typical gift
    median_need: float = 100.0  # RM, typical monthly care cost for one pet
    minimum: float = 0.25  # share of monthly need that counts as basic care
    appeal_wait_corr: float = -0.4  # appealing pets tend to wait less
    wait_skill: float = 0.5  # correlation between predicted and true wait


@dataclass(frozen=True)
class Policy:
    order: str = "popular"  # popular | wait
    share: float = 0.0  # part of every gift sent to the shared fund
    overflow: bool = False  # money beyond a pet's need goes to the shared fund
    payout: str = "month_end"  # month_end (gaps are known) | forecast (gaps are predicted)
    pooled: bool = False  # everything is split equally, donors choose nothing


POLICIES = {
    "Popular first": Policy(),
    "Longest wait first": Policy(order="wait"),
    "Equal split": Policy(pooled=True),
    "Popular first + fund": Policy(overflow=True),
    "Longest wait first + fund": Policy(order="wait", overflow=True),
    "Popular first + fund + 10%": Policy(overflow=True, share=0.10),
}


def _related(x: np.ndarray, corr: float, rng: np.random.Generator) -> np.ndarray:
    return corr * x + np.sqrt(1 - corr**2) * rng.standard_normal(len(x))


def make_month(s: Settings, gifts, gift_prob, rng: np.random.Generator) -> dict:
    """Draw the pets and visitors once, so every policy faces exactly the same month."""
    appeal = rng.standard_normal(s.pets)
    wait = _related(appeal, s.appeal_wait_corr, rng)
    return {
        "appeal": appeal,
        "wait": wait,
        "wait_pred": _related(wait, s.wait_skill, rng),
        "need": s.median_need * np.exp(0.35 * rng.standard_normal(s.pets)),
        "gift": s.median_gift * rng.choice(gifts, size=s.visitors, p=gift_prob),
        "taste": rng.gumbel(size=(s.visitors, s.pets)),
        "u_give": rng.random(s.visitors),
        "u_leave": rng.random(s.visitors),
    }


def run_month(s: Settings, p: Policy, m: dict, put_off: float = 0.0) -> dict:
    """Run one policy. `put_off` is the share of donors who leave because of the shared fund."""
    key = m["appeal"] if p.order == "popular" else m["wait_pred"]
    rank = np.empty(s.pets)
    rank[np.argsort(-key)] = np.arange(s.pets)
    pull = s.appeal_pull * m["appeal"] - rank / s.attention
    seen = np.exp(-rank / s.attention)

    need, got = m["need"], np.zeros(s.pets)
    pool = raised = 0.0
    for v in range(s.visitors):
        open_pets = got < need
        if not open_pets.any():
            break
        view = seen * open_pets
        page_appeal = view @ m["appeal"] / view.sum()
        chance = s.base_give * np.exp(s.page_pull * page_appeal)
        if m["u_give"][v] >= chance or m["u_leave"][v] < put_off:
            continue
        gift = m["gift"][v]
        raised += gift
        if p.pooled:
            pool += gift
            continue
        pet = int(np.argmax(np.where(open_pets, pull + m["taste"][v], -np.inf)))
        direct = gift * (1 - p.share)
        pool += gift - direct
        if p.overflow:
            kept = min(direct, need[pet] - got[pet])
            pool += direct - kept
            direct = kept
        got[pet] += direct

    chosen = got.copy()
    if p.pooled:
        got = np.full(s.pets, pool / s.pets)
    elif pool > 0:
        got = got + _pay_fund(pool, got, need, s, p, m)

    ratio = got / need
    long_wait = m["wait"] >= np.quantile(m["wait"], 0.75)
    return {
        "raised": raised,
        "zero": float((got <= 0).mean()),
        "basic_care": float((ratio >= s.minimum - 1e-9).mean()),
        "long_wait_care": float((ratio[long_wait] >= s.minimum - 1e-9).mean()),
        "need_met": float(np.minimum(got, need).sum() / need.sum()),
        "beyond_need": float(np.maximum(got - need, 0).sum() / raised) if raised else 0.0,
        "to_fund": float(pool / raised) if raised else 0.0,
        "chosen_zero": float((chosen <= 0).mean()),
        "given": float(got.sum()),
    }


def _pay_fund(pool, got, need, s: Settings, p: Policy, m: dict) -> np.ndarray:
    """Bring pets up to basic care, longest predicted wait first, then share what is left."""
    paid = np.zeros(s.pets)
    floor = s.minimum * need
    if p.payout == "month_end":
        gap = np.maximum(floor - got, 0)
        queue = np.argsort(-m["wait_pred"])
    else:  # decide in advance: guess that the least appealing-looking pets will be missed
        gap = floor.copy()
        queue = np.argsort(_related(m["appeal"], 0.5, np.random.default_rng(0)))
    for pet in queue:
        if pool <= 0:
            return paid
        paid[pet] = min(gap[pet], pool)
        pool -= paid[pet]
    room = np.maximum(need - got - paid, 0)
    if room.sum() > 0:
        extra = room * min(1.0, pool / room.sum())
        paid += extra
        pool -= extra.sum()
    return paid + pool / s.pets


def compare(s: Settings, policies: dict[str, Policy], gifts, gift_prob, months=200, seed=7, put_off=None):
    """Average every policy over the same simulated months. Returns {policy: {metric: array}}."""
    put_off = put_off or {}
    runs = {name: [] for name in policies}
    for child in np.random.SeedSequence(seed).spawn(months):
        month = make_month(s, gifts, gift_prob, np.random.default_rng(child))
        for name, policy in policies.items():
            runs[name].append(run_month(s, policy, month, put_off.get(name, 0.0)))
    return {n: {k: np.array([r[k] for r in rs]) for k in rs[0]} for n, rs in runs.items()}
