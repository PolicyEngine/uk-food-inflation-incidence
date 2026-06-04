"""Analysis functions for the food-price inflation incidence study.

The functions here take pre-computed ``MicroSeries`` (food-inflation loss,
baseline income, food spending, income deciles, equivalised income,
in_poverty) and return plain Python dictionaries / lists ready for JSON
serialisation. They contain no PolicyEngine imports so they can be unit
tested with synthetic ``MicroSeries`` objects.

Sign convention: ``loss`` is a POSITIVE £ amount that households lose to
food inflation. An ``offset`` is a positive cash payment that reduces the
net loss (``net_loss = loss - offset``).
"""

from __future__ import annotations

import math
from typing import Any

import microdf as mdf

LOSS_THRESHOLD = 1.0


def _round_or_none(value: float, ndigits: int) -> float | None:
    if math.isnan(value):
        return None
    return round(float(value), ndigits)


def compute_summary(
    loss: mdf.MicroSeries,
    income_baseline: mdf.MicroSeries,
) -> dict[str, Any]:
    """Aggregate the real-income loss from a food-price shock."""
    affected_mask = loss > LOSS_THRESHOLD

    total_loss = float(loss.sum())
    n_affected = float(affected_mask.sum())
    avg_loss = float(loss.mean())
    baseline_total = float(income_baseline.sum())
    loss_pct = total_loss / baseline_total * 100

    return {
        "total_loss_bn": round(total_loss / 1e9, 3),
        "total_loss_mn": round(total_loss / 1e6, 1),
        "avg_loss_per_hh": _round_or_none(avg_loss, 0),
        "loss_pct_of_income": round(loss_pct, 3),
        "n_affected": int(round(n_affected)),
    }


def compute_decile_breakdown(
    loss: mdf.MicroSeries,
    income_baseline: mdf.MicroSeries,
    food_spend: mdf.MicroSeries,
    deciles: mdf.MicroSeries,
) -> list[dict[str, Any]]:
    """Mean loss, loss-as-share-of-income and food budget share per decile.

    Regressivity shows up as ``loss_pct_of_income`` and ``food_budget_share``
    falling as the decile rises.
    """
    mean_loss = loss.groupby(deciles).mean()
    loss_pct = (
        loss.groupby(deciles).sum() / income_baseline.groupby(deciles).sum()
    ) * 100
    food_share = (
        food_spend.groupby(deciles).sum()
        / income_baseline.groupby(deciles).sum()
    ) * 100
    mean_food = food_spend.groupby(deciles).mean()

    rows: list[dict[str, Any]] = []
    for d in sorted(d for d in mean_loss.index if 1 <= int(d) <= 10):
        rows.append(
            {
                "decile": int(d),
                "mean_loss": round(float(mean_loss.loc[d]), 0),
                "loss_pct_of_income": round(float(loss_pct.loc[d]), 3),
                "food_budget_share": round(float(food_share.loc[d]), 3),
                "mean_food_spend": round(float(mean_food.loc[d]), 0),
            }
        )
    return rows


def compute_inequality_poverty(
    equiv_pre: mdf.MicroSeries,
    equiv_post: mdf.MicroSeries,
    pov_pre: mdf.MicroSeries,
    pov_post: mdf.MicroSeries,
) -> dict[str, Any]:
    """Gini and headline poverty rate, pre- vs post-shock (or post-offset).

    All four inputs must be person-level ``MicroSeries`` (use
    ``sim.calculate(var, period=year, map_to='person')``). ``pre`` is the
    baseline before the food-price shock; ``post`` is after the shock (and,
    for the offset block, after the cash payment).
    """
    gini_pre = float(equiv_pre.gini(negatives="zero"))
    gini_post = float(equiv_post.gini(negatives="zero"))

    rate_pre = float(pov_pre.mean()) * 100
    rate_post = float(pov_post.mean()) * 100
    poor_pre = float(pov_pre.sum())
    poor_post = float(pov_post.sum())

    return {
        "gini_pre": round(gini_pre, 6),
        "gini_post": round(gini_post, 6),
        "gini_change_pp": round((gini_post - gini_pre) * 100, 5),
        "poverty_rate_pre": round(rate_pre, 3),
        "poverty_rate_post": round(rate_post, 3),
        "poverty_rate_change_pp": round(rate_post - rate_pre, 3),
        "people_pushed_into_poverty": int(round(poor_post - poor_pre)),
    }


def compute_offset(
    loss: mdf.MicroSeries,
    offset_payment_series: mdf.MicroSeries,
    income_baseline: mdf.MicroSeries,
    deciles: mdf.MicroSeries,
) -> dict[str, Any]:
    """Net loss per decile after a flat cost-of-living cash payment.

    ``offset_payment_series`` is the total household cash payment (sum of the
    flat per-benefit-unit amount across the benefit units in the household).
    Net loss is ``loss - offset``; the payment disproportionately helps lower
    deciles, partly undoing the regressive shock.
    """
    net_loss = loss - offset_payment_series

    mean_loss = loss.groupby(deciles).mean()
    mean_offset = offset_payment_series.groupby(deciles).mean()
    mean_net = net_loss.groupby(deciles).mean()
    net_pct = (
        net_loss.groupby(deciles).sum()
        / income_baseline.groupby(deciles).sum()
    ) * 100

    by_decile: list[dict[str, Any]] = []
    for d in sorted(d for d in mean_loss.index if 1 <= int(d) <= 10):
        by_decile.append(
            {
                "decile": int(d),
                "mean_loss": round(float(mean_loss.loc[d]), 0),
                "mean_offset": round(float(mean_offset.loc[d]), 0),
                "mean_net_loss": round(float(mean_net.loc[d]), 0),
                "net_pct_of_income": round(float(net_pct.loc[d]), 3),
            }
        )

    total_offset = float(offset_payment_series.sum())
    return {
        "by_decile": by_decile,
        "total_offset_bn": round(total_offset / 1e9, 3),
        "mean_net_loss": round(float(net_loss.mean()), 0),
    }
