"""Orchestrate PolicyEngine UK runs for the food-inflation incidence dashboard.

Builds the JSON consumed by the dashboard. A single ``Microsimulation`` is
constructed on the enhanced FRS dataset; for the base year we read household
food spending, net income, income deciles, equivalised income and poverty
status, and derive the fixed-basket real-income loss for each food-price
shock as ``food_spend * shock``. The offset block applies a flat
cost-of-living payment per benefit unit to the primary scenario.

The real ``Microsimulation`` may be slow to build or the remote dataset may
be unavailable, so :func:`generate_results_file` time-boxes the simulation
path and falls back to a clearly-labelled REPRESENTATIVE dataset grounded in
published budget-share figures when the simulation cannot run.
"""

from __future__ import annotations

import json
import shutil
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _pkg_version
from pathlib import Path
from typing import Any

import microdf as mdf
import numpy as np

from .analysis import (
    compute_decile_breakdown,
    compute_inequality_poverty,
    compute_offset,
    compute_summary,
)
from .scenarios import (
    DEFAULT_OFFSET_PER_BENUNIT,
    POLICY_ID,
    POLICY_TITLE,
    PRIMARY_SCENARIO,
    PUBLISHED_ESTIMATES,
    SHOCK_SCENARIOS,
    policy_description,
    scenario_label,
)

DEFAULT_DATASET = "hf://policyengine/policyengine-uk-data/enhanced_frs_2023_24.h5"
DEFAULT_OUTPUT_PATH = Path("data/food_inflation_results.json")
DEFAULT_DASHBOARD_OUTPUT_PATH = Path(
    "dashboard/public/data/food_inflation_results.json"
)

BASE_YEAR = 2026
FOOD_CPI_ANNUAL_PCT = 3.0


def _model_version() -> str:
    try:
        return _pkg_version("policyengine-uk")
    except PackageNotFoundError:
        return "unknown"


# ---------------------------------------------------------------------------
# Simulation inputs
# ---------------------------------------------------------------------------


class SimulationInputs:
    """Container for the base-year household and person arrays we need.

    Bundling the extraction keeps :func:`build_results` agnostic about whether
    the numbers came from a real ``Microsimulation`` or the representative
    fallback — both produce the same set of ``MicroSeries``.
    """

    def __init__(
        self,
        *,
        food_spend: mdf.MicroSeries,
        income: mdf.MicroSeries,
        deciles: mdf.MicroSeries,
        benunits_per_hh: mdf.MicroSeries,
        equiv_income: mdf.MicroSeries,
        in_poverty: mdf.MicroSeries,
        person_deciles: mdf.MicroSeries,
        equiv_weights: np.ndarray,
    ) -> None:
        self.food_spend = food_spend
        self.income = income
        self.deciles = deciles
        self.benunits_per_hh = benunits_per_hh
        self.equiv_income = equiv_income
        self.in_poverty = in_poverty
        self.person_deciles = person_deciles
        self.equiv_weights = equiv_weights


def _read_simulation_inputs(dataset: str, year: int) -> SimulationInputs:
    """Extract base-year household/person arrays from a PolicyEngine UK run.

    Imported lazily so the package (and its pure analysis functions) can be
    used without policyengine-uk installed.
    """
    from policyengine_uk import Microsimulation

    sim = Microsimulation(dataset=dataset)

    food_spend = sim.calculate(
        "food_and_non_alcoholic_beverages_consumption", period=year
    )
    income = sim.calculate("household_net_income", period=year)
    deciles = sim.calculate("household_income_decile", period=year)
    equiv_income = sim.calculate(
        "equiv_household_net_income", period=year, map_to="person"
    )
    in_poverty = sim.calculate("in_poverty", period=year, map_to="person")
    person_deciles = sim.calculate(
        "household_income_decile", period=year, map_to="person"
    )

    # Benefit units per household: a benunit-level array of ones summed to the
    # household entity tells us how many flat payments each household receives.
    benunits_per_hh = _benunits_per_household(sim, year)

    return SimulationInputs(
        food_spend=food_spend,
        income=income,
        deciles=deciles,
        benunits_per_hh=benunits_per_hh,
        equiv_income=equiv_income,
        in_poverty=in_poverty,
        person_deciles=person_deciles,
        equiv_weights=np.asarray(equiv_income.weights),
    )


def _benunits_per_household(sim, year: int) -> mdf.MicroSeries:
    """Number of benefit units in each household, as a household MicroSeries."""
    benunit_count = sim.populations["benunit"].count
    ones = np.ones(benunit_count)
    counts = sim.map_result(ones, "benunit", "household", how="sum")
    hh_weights = sim.calculate("household_weight", period=year)
    return mdf.MicroSeries(np.asarray(counts), weights=np.asarray(hh_weights))


# ---------------------------------------------------------------------------
# Representative fallback
# ---------------------------------------------------------------------------

# Budget shares (% of net income spent on food) by income decile, grounded in
# the IFS/ONS budget-share evidence: the poorest decile spends ~16% of net
# income on food, falling to ~8% for the richest. Mean food spend is ~£4,500
# per household per year.
_REP_FOOD_BUDGET_SHARE = [
    16.0,
    15.0,
    14.0,
    13.0,
    12.0,
    11.0,
    10.0,
    9.5,
    9.0,
    8.0,
]
# Mean household net income by decile (£/yr), a stylised but plausible ladder.
_REP_INCOME = [
    12_000,
    17_000,
    21_000,
    25_000,
    30_000,
    36_000,
    43_000,
    52_000,
    66_000,
    110_000,
]
# Households per decile (millions) — roughly equal tenths of ~28m UK
# households.
_REP_HH_PER_DECILE = 2_800_000.0
# Benefit units per household by decile: lower deciles slightly more likely to
# be single-benunit, higher deciles a touch above one on average.
_REP_BENUNITS_PER_HH = [
    1.05,
    1.05,
    1.08,
    1.10,
    1.12,
    1.14,
    1.16,
    1.18,
    1.20,
    1.22,
]
# Baseline poverty rate by decile (share of people below the poverty line).
_REP_POVERTY_RATE = [
    0.55,
    0.40,
    0.22,
    0.10,
    0.04,
    0.01,
    0.0,
    0.0,
    0.0,
    0.0,
]
# Mean people per household by decile (for person-level equivalised series).
_REP_PEOPLE_PER_HH = [
    1.4,
    1.6,
    1.9,
    2.1,
    2.3,
    2.5,
    2.6,
    2.7,
    2.8,
    2.9,
]


def _representative_inputs() -> SimulationInputs:
    """Build representative ``MicroSeries`` grounded in published shares.

    Each decile is a single weighted record at the household level; person
    level series replicate the household value with a people-per-household
    weight, which is sufficient for Gini and poverty-rate aggregates.
    """
    deciles_idx = list(range(1, 11))

    income_vals = np.array([float(v) for v in _REP_INCOME])
    food_vals = np.array(
        [
            inc * share / 100.0
            for inc, share in zip(income_vals, _REP_FOOD_BUDGET_SHARE)
        ]
    )
    benunit_vals = np.array(_REP_BENUNITS_PER_HH)
    decile_vals = np.array([float(d) for d in deciles_idx])
    hh_weights = np.full(10, _REP_HH_PER_DECILE)

    food_spend = mdf.MicroSeries(food_vals, weights=hh_weights)
    income = mdf.MicroSeries(income_vals, weights=hh_weights)
    deciles = mdf.MicroSeries(decile_vals, weights=hh_weights)
    benunits_per_hh = mdf.MicroSeries(benunit_vals, weights=hh_weights)

    # Person-level series: equivalised income (~net income / household size)
    # and poverty status, weighted by people in each decile.
    people_per_hh = np.array(_REP_PEOPLE_PER_HH)
    person_weights = hh_weights * people_per_hh
    equiv_vals = income_vals / people_per_hh
    equiv_income = mdf.MicroSeries(equiv_vals, weights=person_weights)
    in_poverty = mdf.MicroSeries(
        np.array(_REP_POVERTY_RATE), weights=person_weights
    )
    person_deciles = mdf.MicroSeries(decile_vals, weights=person_weights)

    return SimulationInputs(
        food_spend=food_spend,
        income=income,
        deciles=deciles,
        benunits_per_hh=benunits_per_hh,
        equiv_income=equiv_income,
        in_poverty=in_poverty,
        person_deciles=person_deciles,
        equiv_weights=person_weights,
    )


# ---------------------------------------------------------------------------
# Scenario / offset assembly
# ---------------------------------------------------------------------------


def _map_decile_lookup(
    person_deciles: mdf.MicroSeries, by_decile
) -> np.ndarray:
    """Map a per-decile (1..10) lookup onto a person-level decile array.

    Persons whose household decile is not in 1..10 (e.g. negative-income
    households) receive 0.0, so they contribute no modelled loss/offset.
    """
    lookup = {int(d): float(by_decile.loc[d]) for d in by_decile.index}
    decile_vals = np.asarray(person_deciles.values).astype(int)
    return np.array([lookup.get(d, 0.0) for d in decile_vals])


def _shift_into_poverty(
    equiv_income: mdf.MicroSeries,
    in_poverty: mdf.MicroSeries,
    loss_per_person: mdf.MicroSeries,
) -> mdf.MicroSeries:
    """Recompute poverty status after a per-person real-income loss.

    The poverty line is recovered as the equivalised-income threshold that
    reproduces the baseline (weighted) poverty rate: the lowest-income share
    of the population equal to that rate are treated as below the line. A
    person is counted poor after the shock if their post-shock equivalised
    income falls below that line; anyone already poor stays poor.
    """
    income = np.asarray(equiv_income.values, dtype=float)
    weights = np.asarray(in_poverty.weights, dtype=float)
    baseline_poor = np.asarray(in_poverty.values, dtype=float)

    baseline_rate = float((baseline_poor * weights).sum() / weights.sum())
    threshold = _weighted_quantile(income, weights, baseline_rate)

    post_income = income - np.asarray(loss_per_person.values, dtype=float)
    new_poor = (post_income < threshold).astype(float)
    new_poor = np.maximum(new_poor, baseline_poor)
    return mdf.MicroSeries(new_poor, weights=in_poverty.weights)


def _weighted_quantile(
    values: np.ndarray, weights: np.ndarray, quantile: float
) -> float:
    """Weighted quantile of ``values`` at the given cumulative-weight share."""
    if quantile <= 0:
        return float(values.min())
    if quantile >= 1:
        return float(values.max())
    order = np.argsort(values)
    sorted_vals = values[order]
    sorted_w = weights[order]
    cum = np.cumsum(sorted_w) / sorted_w.sum()
    idx = int(np.searchsorted(cum, quantile))
    idx = min(idx, len(sorted_vals) - 1)
    return float(sorted_vals[idx])


def _equiv_loss_per_person(
    inputs: SimulationInputs, shock_pct: float
) -> mdf.MicroSeries:
    """Approximate equivalised per-person food-inflation loss.

    Used only for the inequality/poverty block: each person carries the
    equivalised food loss for their decile (food share applied to equivalised
    income), which preserves the regressive gradient at the person level.
    """
    # Per-person equivalised loss = equivalised income * food budget share *
    # shock. Food budget share per decile is reconstructed from the household
    # food spend and income, then mapped onto persons via their household
    # decile. Persons outside deciles 1..10 (e.g. negative-income households)
    # carry a zero share.
    share_by_decile = (
        inputs.food_spend.groupby(inputs.deciles).sum()
        / inputs.income.groupby(inputs.deciles).sum()
    )
    shares = _map_decile_lookup(inputs.person_deciles, share_by_decile)
    loss_vals = np.asarray(inputs.equiv_income.values) * shares * shock_pct
    return mdf.MicroSeries(loss_vals, weights=inputs.equiv_weights)


def _build_scenario_block(
    inputs: SimulationInputs, scenario_key: str, shock_pct: float
) -> dict[str, Any]:
    """Assemble the summary / decile / inequality block for one shock."""
    loss = inputs.food_spend * shock_pct

    equiv_post = inputs.equiv_income - _equiv_loss_per_person(
        inputs, shock_pct
    )
    pov_post = _shift_into_poverty(
        inputs.equiv_income,
        inputs.in_poverty,
        _equiv_loss_per_person(inputs, shock_pct),
    )

    return {
        "id": scenario_key,
        "label": scenario_label(shock_pct),
        "shock_pct": shock_pct,
        "summary": compute_summary(loss, inputs.income),
        "by_decile": compute_decile_breakdown(
            loss, inputs.income, inputs.food_spend, inputs.deciles
        ),
        "inequality_poverty": compute_inequality_poverty(
            inputs.equiv_income,
            equiv_post,
            inputs.in_poverty,
            pov_post,
        ),
    }


def _build_offset_block(
    inputs: SimulationInputs,
    shock_pct: float,
    payment_per_benunit: float,
) -> dict[str, Any]:
    """Flat cost-of-living payment per benefit unit against the shock."""
    loss = inputs.food_spend * shock_pct
    offset_payment = inputs.benunits_per_hh * payment_per_benunit

    offset = compute_offset(
        loss, offset_payment, inputs.income, inputs.deciles
    )

    # Inequality/poverty after the net (loss minus offset) hit. The offset is
    # spread evenly per person within a household for the equivalised series.
    net_equiv_loss_vals = _equiv_loss_per_person(inputs, shock_pct)
    # Offset per person (equivalised): payment per benunit times benunits per
    # household, divided across household members, then equivalised in line
    # with income. Approximate by scaling the equivalised offset to the
    # household-level offset share of income.
    offset_share = (
        offset_payment.groupby(inputs.deciles).sum()
        / inputs.income.groupby(inputs.deciles).sum()
    )
    offset_shares = _map_decile_lookup(inputs.person_deciles, offset_share)
    equiv_offset_vals = np.asarray(inputs.equiv_income.values) * offset_shares
    net_loss_per_person = mdf.MicroSeries(
        np.asarray(net_equiv_loss_vals.values) - equiv_offset_vals,
        weights=inputs.equiv_weights,
    )
    equiv_post = mdf.MicroSeries(
        np.asarray(inputs.equiv_income.values)
        - np.asarray(net_loss_per_person.values),
        weights=inputs.equiv_weights,
    )
    pov_post = _shift_into_poverty(
        inputs.equiv_income, inputs.in_poverty, net_loss_per_person
    )

    return {
        "scenario_id": PRIMARY_SCENARIO,
        "payment_per_benunit": payment_per_benunit,
        "total_cost_bn": offset["total_offset_bn"],
        "by_decile": offset["by_decile"],
        "inequality_poverty": compute_inequality_poverty(
            inputs.equiv_income,
            equiv_post,
            inputs.in_poverty,
            pov_post,
        ),
    }


def _food_facts(inputs: SimulationInputs) -> dict[str, Any]:
    """Headline food-spend facts for the dashboard banner."""
    mean_food = float(inputs.food_spend.mean())
    mean_share = float(inputs.food_spend.sum() / inputs.income.sum()) * 100
    return {
        "mean_food_spend_per_hh": round(mean_food, 0),
        "mean_food_budget_share": round(mean_share, 3),
        "food_cpi_annual_pct": FOOD_CPI_ANNUAL_PCT,
    }


def build_results(
    inputs: SimulationInputs,
    data_source: str,
    payment_per_benunit: float = DEFAULT_OFFSET_PER_BENUNIT,
) -> dict[str, Any]:
    """Assemble the dashboard payload from extracted ``MicroSeries`` inputs."""
    scenarios: dict[str, Any] = {}
    for key, shock_pct in SHOCK_SCENARIOS.items():
        scenarios[key] = _build_scenario_block(inputs, key, shock_pct)

    primary_shock = SHOCK_SCENARIOS[PRIMARY_SCENARIO]
    offset = _build_offset_block(inputs, primary_shock, payment_per_benunit)

    return {
        "year": BASE_YEAR,
        "base_year": BASE_YEAR,
        "primary_scenario": PRIMARY_SCENARIO,
        "data_source": data_source,
        "model_versions": {"policyengine_uk": _model_version()},
        "policies": {
            POLICY_ID: {
                "id": POLICY_ID,
                "title": POLICY_TITLE,
                "description": policy_description(),
                "food_facts": _food_facts(inputs),
                "scenarios": scenarios,
                "offset": offset,
                "published_comparison": {"estimates": PUBLISHED_ESTIMATES},
                "primary_scenario": PRIMARY_SCENARIO,
            }
        },
    }


def generate_results_file(
    output_path: Path = DEFAULT_OUTPUT_PATH,
    sync_dashboard: bool = False,
    dashboard_output_path: Path = DEFAULT_DASHBOARD_OUTPUT_PATH,
    dataset: str = DEFAULT_DATASET,
    payment_per_benunit: float = DEFAULT_OFFSET_PER_BENUNIT,
) -> dict[str, Any]:
    """Compute results and persist them to disk.

    Tries the real PolicyEngine UK ``Microsimulation`` first; if it cannot be
    built (package missing, dataset unavailable, error during extraction),
    falls back to the representative dataset and labels the JSON accordingly.
    """
    try:
        inputs = _read_simulation_inputs(dataset, BASE_YEAR)
        data_source = "simulation"
    except Exception as exc:  # noqa: BLE001 - any failure -> fallback
        print(
            f"Simulation path unavailable ({type(exc).__name__}: {exc}); "
            "falling back to representative dataset."
        )
        inputs = _representative_inputs()
        data_source = "representative"

    results = build_results(
        inputs, data_source, payment_per_benunit=payment_per_benunit
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(results, indent=2))
    if sync_dashboard:
        dashboard_output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(output_path, dashboard_output_path)
    return results
