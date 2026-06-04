"""Unit tests for the scenario configuration and helpers.

These tests assert the hard-coded scenario constants and the small
``scenario_id`` / ``scenario_label`` helpers. They do not require
PolicyEngine UK.
"""

from __future__ import annotations

from food_inflation_incidence.scenarios import (
    DEFAULT_OFFSET_PER_BENUNIT,
    PRIMARY_SCENARIO,
    PUBLISHED_ESTIMATES,
    SHOCK_SCENARIOS,
    scenario_id,
    scenario_label,
)


def test_shock_scenarios_keys_and_values():
    assert set(SHOCK_SCENARIOS) == {"shock_3pct", "shock_5pct", "shock_10pct"}
    assert SHOCK_SCENARIOS["shock_3pct"] == 0.03
    assert SHOCK_SCENARIOS["shock_5pct"] == 0.05
    assert SHOCK_SCENARIOS["shock_10pct"] == 0.10


def test_primary_scenario_is_a_defined_shock():
    assert PRIMARY_SCENARIO == "shock_10pct"
    assert PRIMARY_SCENARIO in SHOCK_SCENARIOS


def test_default_offset_per_benunit():
    assert DEFAULT_OFFSET_PER_BENUNIT == 150.0


def test_published_estimates_non_empty_with_required_keys():
    assert isinstance(PUBLISHED_ESTIMATES, list)
    assert len(PUBLISHED_ESTIMATES) > 0
    for est in PUBLISHED_ESTIMATES:
        assert "source" in est
        assert "metric" in est
        assert "value" in est
        assert "url" in est
        # URLs should at least look like links.
        assert str(est["url"]).startswith("http")


def test_scenario_id_matches_scenario_keys():
    # scenario_id takes the fractional shock and rebuilds the SHOCK_SCENARIOS
    # key, so round-tripping every shock value reproduces its key.
    for key, shock_pct in SHOCK_SCENARIOS.items():
        assert scenario_id(shock_pct) == key

    # A couple of explicit cases.
    assert scenario_id(0.10) == "shock_10pct"
    assert scenario_id(0.03) == "shock_3pct"

    # Distinct shocks produce distinct ids.
    ids = {scenario_id(v) for v in SHOCK_SCENARIOS.values()}
    assert len(ids) == len(SHOCK_SCENARIOS)


def test_scenario_label_mentions_shock_magnitude():
    # scenario_label takes the fractional shock and names its percentage.
    assert scenario_label(0.10) == "+10% food prices"
    assert scenario_label(0.03) == "+3% food prices"
    assert scenario_label(0.05) == "+5% food prices"
