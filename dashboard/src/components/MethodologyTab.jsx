import { getFoodFacts, getOffset, getPolicy } from "../lib/dataHelpers";

export default function MethodologyTab({ data }) {
  const policy = getPolicy(data);
  const foodFacts = getFoodFacts(data);
  const offset = getOffset(data);
  const paymentAmount = offset?.payment_per_benunit ?? 150;
  const peVersion = data?.model_versions?.policyengine;
  const peUkVersion = data?.model_versions?.policyengine_uk;

  return (
    <div className="space-y-8">
      <div className="section-card">
        <div className="eyebrow text-slate-500">Overview</div>
        <h2 className="mt-2 text-2xl font-semibold tracking-tight text-slate-900">
          What the dashboard estimates
        </h2>
        <p className="mt-4 text-sm leading-7 text-slate-600">
          This dashboard uses{" "}
          <a
            href="https://github.com/PolicyEngine/policyengine.py"
            target="_blank"
            rel="noreferrer"
          >
            policyengine.py{peVersion ? ` v${peVersion}` : ""}
          </a>
          {peUkVersion ? ` (policyengine-uk v${peUkVersion})` : ""}, a static
          microsimulation model on the enhanced Family Resources Survey, to
          quantify the <strong>distributional incidence</strong> of a rise in
          UK food prices. The core finding is that food-price inflation is{" "}
          <strong>regressive</strong>: low-income households spend a larger
          share of their budget on food, so a given percentage rise in food
          prices costs them a larger share of income than it costs richer
          households.
        </p>
        <p className="mt-4 text-sm leading-7 text-slate-600">
          The dashboard reports, for each modelled food-price shock (3%, 5% and
          10%), the cash loss per household, that loss as a share of net income
          by income decile, the food budget share that drives the regressivity,
          and the effect of a flat cost-of-living payment of £{paymentAmount}{" "}
          per benefit unit as the modellable policy alternative to a (non-
          modellable) supermarket price cap. FRS sample weights are applied so
          all aggregates are population-weighted.
        </p>
      </div>

      <div className="section-card">
        <div className="eyebrow text-slate-500">Method</div>
        <h2 className="mt-2 text-2xl font-semibold tracking-tight text-slate-900">
          The budget-share incidence method
        </h2>
        <p className="mt-4 text-sm leading-7 text-slate-600">
          We treat a food-price shock as a fixed-basket cost-of-living change.
          For each household the first-round loss is approximately the food
          spend multiplied by the shock percentage:
        </p>
        <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs leading-5 text-slate-100">
{`loss = food_and_non_alcoholic_beverages_consumption * shock_pct`}
        </pre>
        <p className="mt-4 text-sm leading-7 text-slate-600">
          This is a <strong>fixed-basket</strong> (Laspeyres-style) measure: it
          holds the quantity of food purchased constant and asks what the same
          basket costs after the price rise. It deliberately ignores
          substitution — households trading down to cheaper items — so it is an{" "}
          <em>upper bound</em> on the short-run welfare loss, and the regressive
          pattern it shows is the first-order incidence, not a behavioural
          equilibrium.
        </p>
        <p className="mt-4 text-sm leading-7 text-slate-600">
          PolicyEngine UK supplies the three variables the method needs, all on
          the enhanced FRS microdata:
        </p>
        <ul className="mt-2 list-disc pl-5 text-sm leading-7 text-slate-600 space-y-1">
          <li>
            <code>food_and_non_alcoholic_beverages_consumption</code> — annual
            household spend on food and non-alcoholic drinks, used as the base
            the shock is applied to.
          </li>
          <li>
            <code>household_income_decile</code> — the income decile each
            household falls into, used to group the incidence.
          </li>
          <li>
            <code>household_net_income</code> — net household income, the
            denominator for expressing the loss as a share of income.
          </li>
        </ul>
      </div>

      <div className="section-card">
        <div className="eyebrow text-slate-500">Counterfactual</div>
        <h2 className="mt-2 text-2xl font-semibold tracking-tight text-slate-900">
          The cost-of-living-payment alternative
        </h2>
        <p className="mt-4 text-sm leading-7 text-slate-600">
          A natural policy response to a food-price spike is a supermarket price
          cap. But a retail price cap is{" "}
          <strong>not directly modellable in PolicyEngine</strong>: it is a
          control on the prices firms charge, not a tax or benefit lever, and
          PolicyEngine is a tax-benefit microsimulation model. It has no
          representation of retailer pricing, supply chains, or the volume
          response a cap would trigger. The model can capture the{" "}
          <strong>household-incidence side</strong> of a price change — who
          would bear the cost — but not the <strong>supply-side response</strong>{" "}
          (whether a cap is honoured, how firms reallocate, or shortages and
          rationing).
        </p>
        <p className="mt-4 text-sm leading-7 text-slate-600">
          We therefore model the closest modellable counterfactual: a flat
          cost-of-living payment of <strong>£{paymentAmount} per benefit unit</strong>.
          Because it is delivered as cash through the tax-benefit system, it{" "}
          <em>is</em> a lever PolicyEngine can represent exactly. We compare the
          mean loss before the payment with the mean net loss after it, by
          decile, to show how much of the regressive loss a flat transfer
          offsets.
        </p>
        <div className="mt-4 rounded-lg border border-primary-200 bg-primary-50 p-4">
          <div className="text-xs font-semibold uppercase tracking-[0.08em] text-primary-700">
            Cash vs cap
          </div>
          <p className="mt-2 text-sm leading-7 text-slate-700">
            The{" "}
            <a
              href="https://ifs.org.uk/"
              target="_blank"
              rel="noreferrer"
            >
              Institute for Fiscal Studies
            </a>{" "}
            argues that targeted cash transfers are generally a more efficient
            and more progressive way to protect low-income households from a
            cost-of-living shock than blanket price controls: a price cap
            subsidises all consumers regardless of need and distorts the market,
            whereas a cash payment can be flat or targeted and leaves relative
            prices — and therefore substitution incentives — intact. This
            dashboard models the cash side of that argument directly.
          </p>
        </div>
      </div>

      <div className="grid gap-8 xl:grid-cols-2">
        <div className="section-card">
          <div className="eyebrow text-slate-500">Included</div>
          <h3 className="mt-2 text-lg font-semibold text-slate-900">
            What the model captures
          </h3>
          <ul className="mt-4 list-disc pl-5 text-sm leading-7 text-slate-600 space-y-1">
            <li>
              First-round household cost of a fixed-basket food-price shock,
              from food spend on the enhanced FRS
            </li>
            <li>
              Distribution of that loss as a share of net income across income
              deciles — the regressivity result
            </li>
            <li>
              The food budget share by decile that explains the pattern
            </li>
            <li>
              The offsetting effect of a flat £{paymentAmount} cost-of-living
              payment per benefit unit, by decile
            </li>
            <li>
              Effect on inequality (Gini) and poverty, before and after the
              payment
            </li>
          </ul>
        </div>

        <div className="section-card">
          <div className="eyebrow text-slate-500">Excluded</div>
          <h3 className="mt-2 text-lg font-semibold text-slate-900">
            Caveats and what the dashboard omits
          </h3>
          <ul className="mt-4 list-disc pl-5 text-sm leading-7 text-slate-600 space-y-1">
            <li>
              <strong>Supermarket price caps are not modellable</strong> — a
              retail price control is not a tax-benefit lever, so only the
              household-incidence side is shown, not the supply-side response
            </li>
            <li>
              <strong>Imputed food spend</strong> — food spending is imputed
              into the FRS rather than directly surveyed, so the absolute
              magnitudes are indicative; the decile <em>pattern</em> is the
              robust result, not the precise £ figures
            </li>
            <li>
              Substitution and other behavioural responses (the fixed basket is
              an upper bound on the loss)
            </li>
            <li>
              Second-round and macroeconomic effects (wages, demand, broader
              inflation pass-through)
            </li>
            <li>
              Any supply-side or market response to a price cap
            </li>
          </ul>
        </div>
      </div>

      <div className="section-card">
        <div className="eyebrow text-slate-500">Sources</div>
        <h3 className="mt-2 text-lg font-semibold text-slate-900">
          Sources and further reading
        </h3>
        <ul className="mt-4 list-disc pl-5 text-sm leading-7 text-slate-600 space-y-1">
          <li>
            <a
              href="https://www.ons.gov.uk/economy/inflationandpriceindices/articles/trackingthelowestcostgroceryitemsukexperimentalanalysis/latest"
              target="_blank"
              rel="noreferrer"
            >
              ONS — Household Costs Indices and food-price tracking
            </a>{" "}
            — decile-specific cost-of-living and food-price inflation.
          </li>
          <li>
            <a href="https://ifs.org.uk/" target="_blank" rel="noreferrer">
              Institute for Fiscal Studies
            </a>{" "}
            — analysis of cost-of-living support and the cash-versus-price-cap
            trade-off.
          </li>
          <li>
            <a
              href="https://commonslibrary.parliament.uk/"
              target="_blank"
              rel="noreferrer"
            >
              House of Commons Library
            </a>{" "}
            — background on food prices and cost-of-living support measures.
          </li>
        </ul>
        {foodFacts?.cpi_food_note ? (
          <p className="mt-3 text-xs text-slate-400">{foodFacts.cpi_food_note}</p>
        ) : null}
      </div>
    </div>
  );
}
