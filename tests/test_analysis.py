"""Unit tests for the pure analysis functions.

These tests build synthetic ``MicroSeries`` objects so they don't need
PolicyEngine UK or its dataset. Expected values are hand-calculated from
the deterministic fixture below.

Sign convention: ``loss`` is a POSITIVE amount (£) a household loses to
food inflation; ``offset`` reduces that loss; ``net_loss = loss - offset``.
"""

from __future__ import annotations

import microdf as mdf
import pytest

from food_inflation_incidence.analysis import (
    compute_decile_breakdown,
    compute_inequality_poverty,
    compute_offset,
    compute_summary,
)


WEIGHT = 1_000_000


@pytest.fixture
def fake_population():
    """Five households, each weighted to represent ~1m households.

    loss        = [100, 80, 60, 40, 0]   (positive £ lost)
    income      = [10k, 20k, 30k, 40k, 50k]
    food_spend  = [2k, 3k, 4k, 5k, 6k]
    deciles     = [1, 2, 3, 4, 5]
    """
    weights = [WEIGHT] * 5
    loss = mdf.MicroSeries([100.0, 80.0, 60.0, 40.0, 0.0], weights=weights)
    income = mdf.MicroSeries(
        [10_000.0, 20_000.0, 30_000.0, 40_000.0, 50_000.0], weights=weights
    )
    food_spend = mdf.MicroSeries(
        [2_000.0, 3_000.0, 4_000.0, 5_000.0, 6_000.0], weights=weights
    )
    deciles = mdf.MicroSeries([1, 2, 3, 4, 5], weights=weights)
    return loss, income, food_spend, deciles


# ---------------------------------------------------------------------------
# compute_summary
# ---------------------------------------------------------------------------


def test_summary_aggregates_match_hand_calculation(fake_population):
    loss, income, _, _ = fake_population
    summary = compute_summary(loss, income)

    # Weighted total loss = 1m * (100 + 80 + 60 + 40 + 0) = 280_000_000
    assert summary["total_loss_mn"] == pytest.approx(280.0, abs=0.1)
    assert summary["total_loss_bn"] == pytest.approx(0.28, abs=0.001)

    # Mean loss across the equally weighted households = 280 / 5 = 56
    assert summary["avg_loss_per_hh"] == pytest.approx(56.0, abs=0.1)

    # loss as % of income = total_loss / total_income * 100
    # = 280_000_000 / (1m * 150_000) * 100 = 0.186667%
    assert summary["loss_pct_of_income"] == pytest.approx(0.18667, abs=0.001)

    # Households with a positive loss = first four = 4m
    assert summary["n_affected"] == pytest.approx(4_000_000, abs=1)


# ---------------------------------------------------------------------------
# compute_decile_breakdown
# ---------------------------------------------------------------------------


def test_decile_breakdown_one_row_per_observed_decile(fake_population):
    loss, income, food_spend, deciles = fake_population
    rows = compute_decile_breakdown(loss, income, food_spend, deciles)

    # One row per observed decile, in order.
    assert [r["decile"] for r in rows] == [1, 2, 3, 4, 5]


def test_decile_breakdown_loss_pct_of_income(fake_population):
    loss, income, food_spend, deciles = fake_population
    rows = compute_decile_breakdown(loss, income, food_spend, deciles)

    # Decile 1: loss 100 on income 10_000 -> 1.0%
    assert rows[0]["mean_loss"] == pytest.approx(100.0, abs=0.01)
    assert rows[0]["loss_pct_of_income"] == pytest.approx(1.0, abs=0.01)

    # Decile 5: loss 0 on income 50_000 -> 0%
    assert rows[4]["mean_loss"] == pytest.approx(0.0, abs=0.01)
    assert rows[4]["loss_pct_of_income"] == pytest.approx(0.0, abs=0.01)


def test_decile_breakdown_food_budget_share_is_food_over_income(fake_population):
    loss, income, food_spend, deciles = fake_population
    rows = compute_decile_breakdown(loss, income, food_spend, deciles)

    # food_budget_share is the food_spend / income share expressed as a
    # percentage. Decile 1: 2_000 / 10_000 = 20.0%.
    assert rows[0]["mean_food_spend"] == pytest.approx(2_000.0, abs=0.1)
    assert rows[0]["food_budget_share"] == pytest.approx(20.0, abs=0.01)

    # Decile 3: 4_000 / 30_000 = 13.333%.
    assert rows[2]["mean_food_spend"] == pytest.approx(4_000.0, abs=0.1)
    assert rows[2]["food_budget_share"] == pytest.approx(13.333, abs=0.01)

    # Food budget share falls as income rises (regressive incidence).
    shares = [r["food_budget_share"] for r in rows]
    assert shares == sorted(shares, reverse=True)


# ---------------------------------------------------------------------------
# compute_offset
# ---------------------------------------------------------------------------


def test_offset_net_loss_is_loss_minus_offset(fake_population):
    loss, income, _, deciles = fake_population
    # A flat £50 offset per household: net = loss - 50.
    offset = mdf.MicroSeries([50.0] * 5, weights=[WEIGHT] * 5)
    result = compute_offset(loss, offset, income, deciles)

    by_decile = result["by_decile"]
    assert [r["decile"] for r in by_decile] == [1, 2, 3, 4, 5]

    # Decile 1: loss 100, offset 50 -> net 50.
    assert by_decile[0]["mean_loss"] == pytest.approx(100.0, abs=0.01)
    assert by_decile[0]["mean_offset"] == pytest.approx(50.0, abs=0.01)
    assert by_decile[0]["mean_net_loss"] == pytest.approx(50.0, abs=0.01)

    # net_loss == loss - offset for every decile (no clamping). Net losses
    # are [50, 30, 10, -10, -50] across deciles 1-5.
    for r in by_decile:
        assert r["mean_net_loss"] == pytest.approx(
            r["mean_loss"] - r["mean_offset"], abs=0.01
        )
    assert by_decile[3]["mean_net_loss"] == pytest.approx(-10.0, abs=0.01)
    assert by_decile[4]["mean_net_loss"] == pytest.approx(-50.0, abs=0.01)

    # Total offset = 1m * (50 * 5) = 250m = 0.25bn
    assert result["total_offset_bn"] == pytest.approx(0.25, abs=0.001)

    # Mean net loss = mean(loss) - mean(offset) = 56 - 50 = 6.
    assert result["mean_net_loss"] == pytest.approx(6.0, abs=0.1)


def test_offset_can_exceed_loss_and_produce_a_net_gain(fake_population):
    loss, income, _, deciles = fake_population
    # A flat £150 offset exceeds the loss for every household, so each net
    # loss is negative (the flat payment over-compensates -> a net gain).
    offset = mdf.MicroSeries([150.0] * 5, weights=[WEIGHT] * 5)
    result = compute_offset(loss, offset, income, deciles)

    for r in result["by_decile"]:
        # net_loss = loss - 150, strictly negative for every decile here.
        assert r["mean_net_loss"] == pytest.approx(
            r["mean_loss"] - 150.0, abs=0.01
        )
        assert r["mean_net_loss"] < 0.0

    # Decile 1: 100 - 150 = -50 on income 10_000 -> -0.5%.
    assert result["by_decile"][0]["mean_net_loss"] == pytest.approx(-50.0, abs=0.01)
    assert result["by_decile"][0]["net_pct_of_income"] == pytest.approx(
        -0.5, abs=0.01
    )

    # Overall mean net loss = 56 - 150 = -94.
    assert result["mean_net_loss"] == pytest.approx(-94.0, abs=0.1)


def test_offset_net_pct_of_income(fake_population):
    loss, income, _, deciles = fake_population
    offset = mdf.MicroSeries([40.0] * 5, weights=[WEIGHT] * 5)
    result = compute_offset(loss, offset, income, deciles)

    # Decile 1: net = 100 - 40 = 60 on income 10_000 -> 0.6%
    assert result["by_decile"][0]["mean_net_loss"] == pytest.approx(60.0, abs=0.01)
    assert result["by_decile"][0]["net_pct_of_income"] == pytest.approx(
        0.6, abs=0.01
    )


# ---------------------------------------------------------------------------
# compute_inequality_poverty
# ---------------------------------------------------------------------------


def test_inequality_poverty_hand_calculation():
    weights = [WEIGHT] * 5
    # Post-shock equivalised income is uniformly £100 lower than pre-shock.
    equiv_pre = mdf.MicroSeries(
        [10_000.0, 20_000.0, 30_000.0, 40_000.0, 50_000.0], weights=weights
    )
    equiv_post = mdf.MicroSeries(
        [9_900.0, 19_900.0, 29_900.0, 39_900.0, 49_900.0], weights=weights
    )
    # Poverty flags: two people in poverty pre-shock, three post-shock,
    # so exactly one person is pushed into poverty.
    pov_pre = mdf.MicroSeries([True, True, False, False, False], weights=weights)
    pov_post = mdf.MicroSeries([True, True, True, False, False], weights=weights)

    result = compute_inequality_poverty(equiv_pre, equiv_post, pov_pre, pov_post)

    # Gini of [10k,20k,30k,40k,50k] equally weighted = 0.26667.
    assert result["gini_pre"] == pytest.approx(0.26667, abs=0.001)
    # Post Gini is marginally higher (a flat cut is regressive in share terms).
    assert result["gini_post"] > result["gini_pre"]
    assert result["gini_change_pp"] == pytest.approx(
        (result["gini_post"] - result["gini_pre"]) * 100, abs=0.001
    )

    # Poverty rate pre = 2/5 = 40%, post = 3/5 = 60%.
    assert result["poverty_rate_pre"] == pytest.approx(40.0, abs=0.01)
    assert result["poverty_rate_post"] == pytest.approx(60.0, abs=0.01)
    assert result["poverty_rate_change_pp"] == pytest.approx(20.0, abs=0.01)

    # One person (weighted 1m) pushed into poverty.
    assert result["people_pushed_into_poverty"] == pytest.approx(
        1_000_000, abs=1
    )
