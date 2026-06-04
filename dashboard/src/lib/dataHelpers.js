/**
 * Data helper functions for the food-price inflation incidence dashboard.
 *
 * These helpers assume the dashboard JSON has been loaded — callers must
 * guard the loading state above. No silent fallbacks: accessing a missing
 * key surfaces as a real error rather than masquerading as empty data.
 */

const POLICY_ID = "food_inflation";

export function getPolicyId(data) {
  if (!data.policies[POLICY_ID]) {
    throw new Error(`Missing policy "${POLICY_ID}" in results data`);
  }
  return POLICY_ID;
}

export function getPolicy(data) {
  const policy = data.policies[POLICY_ID];
  if (!policy) {
    throw new Error(`Missing policy "${POLICY_ID}" in results data`);
  }
  return policy;
}

export function getScenarioOptions(data) {
  const { scenarios } = getPolicy(data);
  return Object.entries(scenarios)
    .map(([id, scenario]) => ({
      id,
      label: scenario.label,
      shock_pct: scenario.shock_pct,
    }))
    .sort((a, b) => a.shock_pct - b.shock_pct);
}

export function getScenarioData(data, scenarioId) {
  const scenario = getPolicy(data).scenarios[scenarioId];
  if (!scenario) {
    throw new Error(`Missing scenario "${scenarioId}" in results data`);
  }
  return scenario;
}

export function getFoodFacts(data) {
  const { food_facts } = getPolicy(data);
  if (!food_facts) {
    throw new Error("Missing food_facts in results data");
  }
  return food_facts;
}

export function getOffset(data) {
  const { offset } = getPolicy(data);
  if (!offset) {
    throw new Error("Missing offset in results data");
  }
  return offset;
}

export function getPublishedComparison(data) {
  const { published_comparison } = getPolicy(data);
  if (!published_comparison) {
    throw new Error("Missing published_comparison in results data");
  }
  return published_comparison;
}

export function getDescription(data) {
  return getPolicy(data).description;
}
