"use client";

import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { colors } from "../lib/colors";
import {
  getDescription,
  getFoodFacts,
  getOffset,
  getPolicy,
  getPublishedComparison,
  getScenarioData,
  getScenarioOptions,
} from "../lib/dataHelpers";
import {
  formatBn,
  formatCount,
  formatCurrency,
  formatPct,
} from "../lib/formatters";
import { getNiceTicks, getTickDomain } from "../lib/chartUtils";
import ChartLogo from "./ChartLogo";
import SectionHeading from "./SectionHeading";

const PALETTE = {
  grid: colors.border.light,
  text: colors.gray[700],
  muted: colors.gray[500],
  loss: colors.error,
  lossSoft: "#FCA5A5",
  pay: colors.primary[600],
  paySoft: colors.primary[400],
  share: colors.primary[500],
  net: colors.primary[700],
};

const AXIS_STYLE = {
  fontSize: 12,
  fill: colors.gray[500],
};

function CustomTooltip({ active, payload, label, formatter, labelFormatter }) {
  if (!active || !payload?.length) return null;
  const headerLabel = labelFormatter ? labelFormatter(label, payload) : label;
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm shadow-lg">
      {headerLabel !== undefined && headerLabel !== null ? (
        <div className="mb-2 font-semibold text-slate-800">{headerLabel}</div>
      ) : null}
      {payload.map((entry) => (
        <div
          className="flex items-center justify-between gap-4"
          key={entry.name}
        >
          <span className="flex items-center gap-2 text-slate-600">
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: entry.color }}
            />
            {entry.name}
          </span>
          <span className="font-medium text-slate-800">
            {formatter ? formatter(entry.value, entry.name) : entry.value}
          </span>
        </div>
      ))}
    </div>
  );
}

function decileLabel(value) {
  return `Decile ${value}`;
}

export default function IncidenceTab({ data }) {
  const policy = useMemo(() => getPolicy(data), [data]);
  const description = useMemo(() => getDescription(data), [data]);
  const foodFacts = useMemo(() => getFoodFacts(data), [data]);
  const scenarioOptions = useMemo(() => getScenarioOptions(data), [data]);

  const defaultScenario =
    scenarioOptions.find((opt) => opt.id === "shock_5pct")?.id ??
    scenarioOptions[0]?.id;
  const [scenarioId, setScenarioId] = useState(defaultScenario);

  const scenario = useMemo(
    () => getScenarioData(data, scenarioId),
    [data, scenarioId],
  );
  const offset = useMemo(() => getOffset(data), [data]);
  const published = useMemo(() => getPublishedComparison(data), [data]);

  const summary = scenario.summary;
  const byDecile = scenario.by_decile;
  const inequality = scenario.inequality_poverty;
  const offsetInequality = offset.inequality_poverty;
  const offsetByDecile = offset.by_decile;

  // Headline regressivity chart — loss as % of net income by decile.
  const lossPctTicks = useMemo(() => {
    const values = byDecile.map((row) => row.loss_pct_of_income);
    return getNiceTicks([0, Math.max(...values)]);
  }, [byDecile]);

  // Food budget share chart.
  const shareTicks = useMemo(() => {
    const values = byDecile.map((row) => row.food_budget_share);
    return getNiceTicks([0, Math.max(...values)]);
  }, [byDecile]);

  // Offset chart — mean loss vs mean net loss after the £150 payment.
  const offsetTicks = useMemo(() => {
    const values = offsetByDecile.flatMap((row) => [
      row.mean_loss,
      row.mean_net_loss,
    ]);
    return getNiceTicks([Math.min(0, ...values), Math.max(0, ...values)]);
  }, [offsetByDecile]);

  const paymentAmount = offset.payment_per_benunit ?? 150;

  return (
    <div className="space-y-8">
      <SectionHeading
        title="Who bears the cost of food-price inflation?"
        description={description}
      />

      {/* Scenario selector — segmented buttons */}
      <div className="section-card">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-xs font-medium uppercase tracking-[0.08em] text-slate-500">
              Food-price shock
            </div>
            <p className="mt-1 text-sm text-slate-500">
              A one-off rise in food and non-alcoholic beverage prices. Loss is
              estimated as food spend × the shock, holding the basket fixed.
            </p>
          </div>
          <div className="flex flex-shrink-0 overflow-hidden rounded-md border border-slate-200 bg-white text-xs font-medium">
            {scenarioOptions.map((opt) => {
              const active = opt.id === scenarioId;
              return (
                <button
                  key={opt.id}
                  type="button"
                  className={`px-3 py-1.5 ${
                    active
                      ? "bg-primary-600 text-white"
                      : "text-slate-600 hover:bg-slate-50"
                  }`}
                  onClick={() => setScenarioId(opt.id)}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Summary cards for the selected scenario */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <div className="metric-card">
          <div className="text-xs font-medium uppercase tracking-[0.08em] text-slate-500">
            Total annual household loss
          </div>
          <div className="mt-2 text-3xl font-bold tracking-tight text-slate-900 tabular-nums">
            {formatBn(summary.total_loss_bn)}
          </div>
          <div className="mt-1 text-sm text-slate-500">
            Aggregate cost of the shock to UK households per year.
          </div>
        </div>

        <div className="metric-card">
          <div className="text-xs font-medium uppercase tracking-[0.08em] text-slate-500">
            Average loss per household
          </div>
          <div className="mt-2 text-3xl font-bold tracking-tight text-slate-900 tabular-nums">
            {formatCurrency(summary.avg_loss_per_hh)}
          </div>
          <div className="mt-1 text-sm text-slate-500">
            Mean extra food cost across all households.
          </div>
        </div>

        <div className="metric-card">
          <div className="text-xs font-medium uppercase tracking-[0.08em] text-slate-500">
            Loss as % of net income
          </div>
          <div className="mt-2 text-3xl font-bold tracking-tight text-slate-900 tabular-nums">
            {formatPct(summary.loss_pct_of_income, 2)}
          </div>
          <div className="mt-1 text-sm text-slate-500">
            Population-wide average — far higher for low-income deciles.
          </div>
        </div>

        <div className="metric-card">
          <div className="text-xs font-medium uppercase tracking-[0.08em] text-slate-500">
            Households affected
          </div>
          <div className="mt-2 text-3xl font-bold tracking-tight text-slate-900 tabular-nums">
            {formatCount(summary.n_affected)}
          </div>
          <div className="mt-1 text-sm text-slate-500">
            Households with non-zero food spending in the FRS.
          </div>
        </div>
      </div>

      {/* BAR CHART 1 — headline regressivity */}
      <div className="section-card">
        <SectionHeading
          title="Food inflation is regressive"
          description="Loss from the food-price shock as a share of household net income, by income decile. The poorest deciles lose a much larger share of income than the richest."
        />
        <div className="h-[380px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={byDecile}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.grid} />
              <XAxis
                dataKey="decile"
                tick={AXIS_STYLE}
                tickLine={false}
              />
              <YAxis
                ticks={lossPctTicks}
                domain={getTickDomain(lossPctTicks)}
                tick={AXIS_STYLE}
                tickLine={false}
                axisLine={false}
                tickFormatter={(v) => `${Number(v).toFixed(2)}%`}
              />
              <ReferenceLine y={0} stroke={colors.gray[400]} strokeWidth={1} />
              <Tooltip
                content={
                  <CustomTooltip
                    formatter={(v) => `${Number(v).toFixed(2)}%`}
                    labelFormatter={(v) => decileLabel(v)}
                  />
                }
              />
              <Bar
                dataKey="loss_pct_of_income"
                name="Loss as % of net income"
                radius={[6, 6, 0, 0]}
                fill={PALETTE.loss}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <ChartLogo />
      </div>

      {/* BAR CHART 2 — food budget share, the "why" */}
      <div className="section-card">
        <SectionHeading
          title="Why: food is a bigger slice of low-income budgets"
          description="Food and non-alcoholic beverages as a share of total household spending, by income decile. Because low-income households spend proportionally more on food, the same percentage price rise costs them a larger share of income."
        />
        <div className="h-[380px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={byDecile}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.grid} />
              <XAxis
                dataKey="decile"
                tick={AXIS_STYLE}
                tickLine={false}
              />
              <YAxis
                ticks={shareTicks}
                domain={getTickDomain(shareTicks)}
                tick={AXIS_STYLE}
                tickLine={false}
                axisLine={false}
                tickFormatter={(v) => `${Number(v).toFixed(0)}%`}
              />
              <ReferenceLine y={0} stroke={colors.gray[400]} strokeWidth={1} />
              <Tooltip
                content={
                  <CustomTooltip
                    formatter={(v) => `${Number(v).toFixed(1)}%`}
                    labelFormatter={(v) => decileLabel(v)}
                  />
                }
              />
              <Bar
                dataKey="food_budget_share"
                name="Food budget share"
                radius={[6, 6, 0, 0]}
                fill={PALETTE.share}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <ChartLogo />
      </div>

      {/* BAR CHART 3 — cost-of-living-payment offset */}
      <div className="section-card">
        <SectionHeading
          title={`A flat £${paymentAmount} payment is progressive against the loss`}
          description={`Mean food-price loss per household compared with the mean net loss after a flat cost-of-living payment of £${paymentAmount} per benefit unit. Because the payment is flat in cash terms, it offsets a far larger share of the loss for low-income deciles, where the loss is also concentrated.`}
        />
        <div className="h-[380px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={offsetByDecile}
              margin={{ top: 10, right: 12, left: 4, bottom: 8 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.grid} />
              <XAxis
                dataKey="decile"
                tick={AXIS_STYLE}
                tickLine={false}
              />
              <YAxis
                ticks={offsetTicks}
                domain={getTickDomain(offsetTicks)}
                tick={AXIS_STYLE}
                tickLine={false}
                axisLine={false}
                tickFormatter={(v) => formatCurrency(v)}
              />
              <ReferenceLine y={0} stroke={colors.gray[400]} strokeWidth={1} />
              <Tooltip
                content={
                  <CustomTooltip
                    formatter={(v) => `${formatCurrency(v)}/yr`}
                    labelFormatter={(v) => decileLabel(v)}
                  />
                }
              />
              <Legend
                wrapperStyle={{ fontSize: 12, paddingTop: 12 }}
                iconSize={10}
                verticalAlign="bottom"
              />
              <Bar
                dataKey="mean_loss"
                name="Loss before payment"
                radius={[6, 6, 0, 0]}
                fill={PALETTE.loss}
              />
              <Bar
                dataKey="mean_net_loss"
                name={`Net loss after £${paymentAmount}`}
                radius={[6, 6, 0, 0]}
                fill={PALETTE.pay}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <ChartLogo />
      </div>

      {/* Inequality / poverty panel */}
      <div className="section-card">
        <SectionHeading
          title="Inequality and poverty"
          description={`Effect of the food-price shock on inequality and poverty, and the residual effect after the flat £${paymentAmount} cost-of-living payment offsets part of the loss.`}
        />
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-sm tabular-nums">
            <thead>
              <tr className="border-b border-slate-200 text-left text-[11px] uppercase tracking-wide text-slate-400">
                <th className="py-2 pr-4 font-medium">Measure</th>
                <th className="py-2 pr-4 font-medium">Shock only</th>
                <th className="py-2 pr-0 font-medium">After £{paymentAmount} payment</th>
              </tr>
            </thead>
            <tbody className="text-slate-700">
              <tr className="border-b border-slate-100">
                <td className="py-3 pr-4">
                  <div className="font-semibold">Gini change</div>
                  <div className="mt-0.5 text-xs font-normal text-slate-500">
                    Change in the Gini coefficient of net income.
                  </div>
                </td>
                <td className="py-3 pr-4 font-medium">
                  {inequality.gini_change_pp >= 0 ? "+" : "−"}
                  {Math.abs(inequality.gini_change_pp).toFixed(3)} pp
                </td>
                <td className="py-3 pr-0 font-medium">
                  {offsetInequality.gini_change_pp >= 0 ? "+" : "−"}
                  {Math.abs(offsetInequality.gini_change_pp).toFixed(3)} pp
                </td>
              </tr>
              <tr className="border-b border-slate-100">
                <td className="py-3 pr-4">
                  <div className="font-semibold">Poverty rate change</div>
                  <div className="mt-0.5 text-xs font-normal text-slate-500">
                    Percentage-point change in the headline poverty rate.
                  </div>
                </td>
                <td className="py-3 pr-4 font-medium">
                  {inequality.poverty_rate_change_pp >= 0 ? "+" : ""}
                  {inequality.poverty_rate_change_pp.toFixed(2)} pp
                </td>
                <td className="py-3 pr-0 font-medium">
                  {offsetInequality.poverty_rate_change_pp >= 0 ? "+" : ""}
                  {offsetInequality.poverty_rate_change_pp.toFixed(2)} pp
                </td>
              </tr>
              <tr>
                <td className="py-3 pr-4">
                  <div className="font-semibold">People pushed into poverty</div>
                  <div className="mt-0.5 text-xs font-normal text-slate-500">
                    Net change in the number of people below the poverty line.
                  </div>
                </td>
                <td className="py-3 pr-4 font-medium">
                  {formatCount(inequality.people_pushed_into_poverty)}
                </td>
                <td className="py-3 pr-0 font-medium">
                  {formatCount(offsetInequality.people_pushed_into_poverty)}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* Published comparison table */}
      <div className="section-card">
        <SectionHeading
          title="Published comparison"
          description="External estimates of the regressivity of food and cost-of-living inflation, for context against the figures above."
        />
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-[11px] uppercase tracking-wide text-slate-400">
                <th className="py-2 pr-4 font-medium">Source</th>
                <th className="py-2 pr-4 font-medium">Metric</th>
                <th className="py-2 pr-0 font-medium">Value</th>
              </tr>
            </thead>
            <tbody className="text-slate-700">
              {published.estimates.map((est, i) => (
                <tr
                  key={`${est.source}-${i}`}
                  className="border-b border-slate-100 last:border-b-0"
                >
                  <td className="py-3 pr-4 font-semibold">
                    {est.url ? (
                      <a
                        href={est.url}
                        target="_blank"
                        rel="noreferrer"
                        className="underline decoration-slate-300 hover:decoration-slate-500"
                      >
                        {est.source}
                      </a>
                    ) : (
                      est.source
                    )}
                  </td>
                  <td className="py-3 pr-4">{est.metric}</td>
                  <td className="py-3 pr-0 font-medium tabular-nums">
                    {est.value}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {foodFacts?.cpi_food_note ? (
          <p className="mt-3 text-xs text-slate-400">{foodFacts.cpi_food_note}</p>
        ) : null}
      </div>
    </div>
  );
}
