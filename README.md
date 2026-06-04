# UK food price inflation incidence

PolicyEngine UK-based analysis of the distributional incidence of UK
food-price inflation, plus a cost-of-living-payment counterfactual that
serves as the analytical alternative to a supermarket price cap. For each
household we estimate the annual loss from a food-price shock as a
budget-share effect on `food_and_non_alcoholic_beverages_consumption`, then
model a flat cost-of-living payment per benefit unit that offsets it.
Results are reported by income decile to show that food inflation is
regressive and that targeted cash transfers are a more efficient response
than capping prices. This mirrors the IFS/ONS budget-share approach. We
model food-price shocks of +3% / +5% / +10% (primary scenario = +10%) and a
£150-per-benefit-unit offset.

## Repository layout

```
src/food_inflation_incidence/   Python package (analysis + pipeline + CLI)
tests/                          Pytest suite for the analysis functions
dashboard/                      Next.js dashboard (Impact + Methodology tabs)
data/                           Pipeline output (food_inflation_results.json)
docs/                           Additional documentation
```

## Quick start

```bash
conda activate python313
pip install -e '.[simulation,dev]'
pytest
food-inflation-build --sync-dashboard
cd dashboard && npm install && npm run dev
```

`food-inflation-build` runs the enhanced-FRS microsimulation, applies each
food-price shock scenario (+3% / +5% / +10%), computes the per-household
annual food-inflation loss from the food budget share, layers a flat
£150-per-benefit-unit cost-of-living payment on top, aggregates the results
by income decile, and writes `data/food_inflation_results.json`. Adding
`--sync-dashboard` also copies the JSON to
`dashboard/public/data/food_inflation_results.json` so the dashboard picks
it up.

## Method

The core estimate is a fixed-basket, budget-share incidence calculation. For
a food-price shock of `s` percent, a household that currently spends
`food_and_non_alcoholic_beverages_consumption` per year on food and
non-alcoholic beverages faces an approximate first-round annual loss of:

```
food_inflation_loss ≈ food_and_non_alcoholic_beverages_consumption × s
```

Holding the basket fixed (no substitution), this is the extra amount the
household must spend to buy the same food. Because lower-income households
devote a larger share of their budget to food, the same percentage shock
costs them more relative to income — so the loss is regressive when measured
against household income. We aggregate the loss by household income decile to
make that pattern visible.

The cash-vs-cap framing follows the IFS view that the policy question is not
whether to hold down a headline price, but how to protect household budgets
efficiently. A supermarket price cap would suppress the observed price of
food while requiring support for producers and risking shortages and
deadweight loss. The modellable alternative is a flat cost-of-living payment:
here a £150 payment per benefit unit. We compare each household's food-
inflation loss to the offsetting payment to show how much of the loss is
recovered across the income distribution, and to illustrate why redirecting
cash to households is the cleaner lever.

## What this does NOT model

This analysis does **not** simulate a supermarket price cap. A price cap is
not directly modellable in PolicyEngine UK: it is a supply-side intervention
on market prices, and the model has no representation of retailer pricing,
producer support payments, or the quantity/supply response a cap would
trigger. We therefore do not claim to estimate the welfare or fiscal effect
of a cap itself. What we model is (1) the distributional incidence of a
food-price shock under a fixed basket and (2) a cash cost-of-living payment
as the analytical counterfactual to a cap. There is no behavioural or
supply-side response in either leg — the estimates are static, first-round
magnitudes.

## Sources

- [ONS Household Costs Indices for UK household groups (July to September 2025)](https://www.ons.gov.uk/economy/inflationandpriceindices/bulletins/householdcostsindicesforukhouseholdgroups/julytoseptember2025) — food budget shares and household-group cost indices used to motivate the regressivity result.
- [IFS: Initial response to the SNP's manifesto](https://ifs.org.uk/articles/initial-response-snps-manifesto) — the cash-vs-cap efficiency argument.
- [IFS: The cost of living crisis: who is hit by recent price increases?](https://ifs.org.uk/articles/cost-living-crisis-who-hit-recent-price-increases) — budget-share incidence of price increases across the distribution.
- [House of Commons Library: Food price inflation briefing](https://commonslibrary.parliament.uk/research-briefings/cdp-2026-0004/) — UK food inflation context and policy background.
