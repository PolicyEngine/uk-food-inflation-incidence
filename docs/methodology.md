# Methodology

This document describes the method behind the distributional incidence of UK
food-price inflation and the cost-of-living-payment counterfactual modelled
in PolicyEngine UK.

## Fixed-basket budget-share loss

We measure the first-round burden of a food-price shock as a fixed-basket
budget-share effect. For each household in the enhanced Family Resources
Survey (FRS), PolicyEngine UK reports annual spend on food and non-alcoholic
beverages via the `food_and_non_alcoholic_beverages_consumption` variable.
For a food-price shock of `s` percent (we run +3%, +5% and +10%, with +10%
as the primary scenario), the approximate annual loss to a household is:

```
food_inflation_loss ≈ food_and_non_alcoholic_beverages_consumption × s
```

The interpretation is a fixed basket: we assume the household continues to
buy the same quantity of food, so the loss is simply the extra cash needed to
afford the unchanged basket at the higher price. This is the standard
budget-share / cost-of-living approach used by the IFS and embedded in the
ONS Household Costs Indices, and it deliberately omits substitution toward
cheaper goods, which would make the true welfare loss somewhat smaller.

## Why food inflation is regressive

Food is a necessity, and lower-income households spend a larger share of
their total budget on it. A uniform percentage shock to food prices
therefore lands more heavily, relative to income, on poorer households than
on richer ones — the hallmark of a regressive price change.

The ONS Household Costs Indices for July to September 2025 illustrate the
pattern across household groups: lower-income households experienced a higher
food-driven cost index than higher-income households. In the ONS figures the
second-from-bottom income decile saw roughly a 4.2% effect versus about 4.0%
for the second-from-top (decile 9) in September 2025. The gap looks small in
index terms, but because it sits on top of a much larger food budget share at
the bottom of the distribution, the cash loss as a proportion of income is
materially larger for low-income households. We report the modelled loss by
household income decile so this regressivity is explicit.

## Cost-of-living-payment counterfactual

The policy question framed here is not whether to hold a headline food price
down, but how to protect household budgets. The analytical counterfactual we
model is a flat cost-of-living payment of £150 per benefit unit, layered on
top of the post-shock world. For each benefit unit we add the £150 payment
and then re-examine net incomes and the share of the food-inflation loss that
is recovered, by income decile.

Because the payment is a fixed cash amount per benefit unit while the loss
scales with food spend, the payment recovers a larger share of the loss for
lower-income households (smaller absolute baskets) than for higher-income
households. This is the targeting logic behind cash transfers as a response
to food inflation.

## Cash vs cap

A supermarket price cap and a cost-of-living cash payment are alternative
responses to the same problem. The IFS argument — reflected in its initial
response to the SNP manifesto and its work on the cost-of-living crisis — is
that redirecting cash directly to households is more efficient than capping
prices and then supporting producers to keep them supplying at the capped
price. A cap distorts the market, requires offsetting producer support,
risks shortages and creates deadweight loss, and is poorly targeted because
it subsidises all consumers regardless of need. A cash payment can be
targeted (e.g. per benefit unit, or means-tested) and leaves prices to clear
the market. This repository models the cash leg directly and uses it as the
modellable stand-in for the cap, which it does not simulate.

## Limitations

- **The price cap is not modelled.** A supermarket price cap is a supply-side
  intervention on market prices. PolicyEngine UK has no representation of
  retailer pricing, producer support, or supply response, so the cap itself
  cannot be simulated. We model only the food-price-shock incidence and the
  cash counterfactual.
- **Food spend is imputed.** `food_and_non_alcoholic_beverages_consumption`
  is imputed onto the FRS microdata rather than directly surveyed, so the
  per-household losses should be read as indicative magnitudes, not precise
  household-level estimates. The distributional pattern is more robust than
  any single point estimate.
- **Static, first-round only.** There is no behavioural response in either
  leg. We hold the food basket fixed (no substitution away from food as
  prices rise) and we do not model second-round effects, labour-supply
  responses, or take-up changes. The figures are static, first-round
  magnitudes.

## Sources

- [ONS Household Costs Indices for UK household groups (July to September 2025)](https://www.ons.gov.uk/economy/inflationandpriceindices/bulletins/householdcostsindicesforukhouseholdgroups/julytoseptember2025)
- [IFS: Initial response to the SNP's manifesto](https://ifs.org.uk/articles/initial-response-snps-manifesto)
- [IFS: The cost of living crisis: who is hit by recent price increases?](https://ifs.org.uk/articles/cost-living-crisis-who-hit-recent-price-increases)
- [House of Commons Library: Food price inflation briefing](https://commonslibrary.parliament.uk/research-briefings/cdp-2026-0004/)
