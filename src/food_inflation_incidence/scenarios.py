"""Scenario configuration for the UK food-price inflation incidence study.

This dashboard models the distributional incidence of food-price inflation
using the IFS/ONS budget-share method: because low-income households spend a
larger share of their net income on food, an across-the-board rise in food
prices is regressive. The per-household annual loss is treated as a
fixed-basket real-income loss::

    loss = food_and_non_alcoholic_beverages_consumption * shock_pct

Three illustrative price shocks are modelled (+3%, +5%, +10%), with +10% as
the primary scenario. As a policy alternative to a (non-modellable) price
cap, we model a flat cost-of-living cash payment per benefit unit that
offsets part of the loss; the targeted-cash counterfactual is the
mechanism PolicyEngine UK can actually represent.
"""

from __future__ import annotations

POLICY_ID = "food_inflation"
POLICY_TITLE = "Food price inflation incidence"

# Price-shock scenarios: scenario id -> fractional rise in food prices.
SHOCK_SCENARIOS: dict[str, float] = {
    "shock_3pct": 0.03,
    "shock_5pct": 0.05,
    "shock_10pct": 0.10,
}
PRIMARY_SCENARIO = "shock_10pct"

# Flat cost-of-living payment per benefit unit (£/year) used in the offset
# counterfactual against the primary scenario.
DEFAULT_OFFSET_PER_BENUNIT = 150.0


def scenario_id(shock_pct: float) -> str:
    """Stable id for a price-shock scenario, e.g. ``shock_10pct``."""
    return f"shock_{int(round(shock_pct * 100))}pct"


def scenario_label(shock_pct: float) -> str:
    """Human-readable label, e.g. ``+10% food prices``."""
    return f"+{int(round(shock_pct * 100))}% food prices"


def policy_description() -> str:
    """One-paragraph description of the food-inflation incidence analysis."""
    return (
        "Food and non-alcoholic beverages make up a larger share of net "
        "income for poorer households than for richer ones, so an "
        "across-the-board rise in food prices falls hardest on the bottom of "
        "the distribution. Following the IFS/ONS budget-share approach, this "
        "dashboard treats each household's annual food-inflation loss as a "
        "fixed-basket real-income loss equal to its food spending multiplied "
        "by the price shock, and reports how that loss varies by income "
        "decile. Because a statutory price cap cannot be represented in a "
        "tax-benefit microsimulation, the modelled policy alternative is a "
        "flat cost-of-living cash payment per benefit unit, which "
        "disproportionately offsets the loss for lower-income households."
    )


# Published reference points the dashboard compares the modelled figures
# against. Each entry carries a source, the metric it measures, a headline
# value (and machine-readable value where useful) and a URL.
_ONS_HCI_URL = (
    "https://www.ons.gov.uk/economy/inflationandpriceindices/articles/"
    "householdcostsindicesfortheuk/september2025"
)
_ONS_CPI_URL = (
    "https://www.ons.gov.uk/economy/inflationandpriceindices/bulletins/"
    "consumerpriceinflation/latest"
)
_IFS_URL = (
    "https://ifs.org.uk/articles/"
    "how-have-recent-rises-cost-living-affected-different-households"
)

PUBLISHED_ESTIMATES = [
    {
        "source": "ONS Household Costs Indices",
        "metric": "Annual HCI inflation, income decile 2 (poorest)",
        "value": "4.2%",
        "value_pct": 4.2,
        "year": "Sep 2025",
        "url": _ONS_HCI_URL,
    },
    {
        "source": "ONS Household Costs Indices",
        "metric": "Annual HCI inflation, income decile 9 (richer)",
        "value": "4.0%",
        "value_pct": 4.0,
        "year": "Sep 2025",
        "url": _ONS_HCI_URL,
    },
    {
        "source": "ONS Consumer Prices",
        "metric": "Food and non-alcoholic beverages CPI annual rate",
        "value": "~3%",
        "value_pct": 3.0,
        "year": "Apr 2026",
        "url": _ONS_CPI_URL,
    },
    {
        "source": "IFS",
        "metric": (
            "Poorest households spend a larger budget share on food, so "
            "food inflation is regressive (budget-share note)"
        ),
        "value": "~14-16% vs ~8-9% of income on food (poorest vs richest)",
        "year": "2023",
        "url": _IFS_URL,
    },
]
