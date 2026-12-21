// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Interval { estimate: number; lo: number; hi: number; width: number; covers: boolean }
export interface RuleResult { n_sources: number; strat: Interval; unstrat: Interval }
export interface AuditCell { covered: number; trials: number; coverage: number; lo: number; hi: number; below_nominal: boolean }
export type Audit = Record<"v1_prod" | "v1_indep" | "v2_prod" | "v2_indep", AuditCell>;
export interface Target {
  name: string;
  truth: number;
  judge_reranked: boolean;
  family: string;
  rules: Record<string, RuleResult>;
  control_300: { coverage: number; mean_width: number };
  check: Record<"50" | "100", { accept_rate: number; coverage: number; mean_labels: number }>;
  audit: Audit;
  nested: Record<NestedConfig, { cov_subset_truth: number; cov_population_truth: number }>;
  budget: Record<CheckSize, { fallback: Tally; budget_matched: Tally }>;
}
export type CheckSize = "50" | "100";
// AMENDMENT-5 tallies: coverage with its Clopper-Pearson interval.
export interface Tally { covered: number; scored: number; coverage: number; lo: number; hi: number; mean_width: number }
export interface Worst { target: string; coverage: number; coverage_cp: [number, number] }
export interface BudgetAggregate {
  mean_coverage_fallback: number; mean_coverage_budget_mean: number; mean_coverage_budget_target: number; paired_diff_mean: number;
  paired_diff_interval_trial_randomness: [number, number]; mean_width_fallback: number; mean_width_budget_mean: number;
  width_ratio_fallback_over_budget: number; worst_fallback: Worst; worst_budget_mean: Worst; verdict: string;
}
export interface SweepPoint extends Tally { n: number; nan_intervals: number; glide_skipped_sparse: number; glide_failed: number }
export interface SweepEstimator { by_n: SweepPoint[]; smallest_n_pooled_upper_ge_095: number | null; smallest_n_pooled_point_ge_095: number | null; smallest_n_every_system_upper_ge_095: number | null }
export type NestedConfig = "matched_fractions" | "n300";
export type Impl = "first" | "second" | "reference_glide";
export interface Mean { mean: number; lo: number; hi: number; clusters: number }
export interface NestedImpl { cov_subset_truth: Mean; cov_population_truth: Mean; paired_diff: Mean; mean_width: number; verdict: string }
export interface GapBin { bin: string; pairs: number; cov_subset_truth: number; cov_population_truth: number }
export interface Nested {
  subsets: number;
  draws: number;
  configs: Record<NestedConfig, { population_rows: number; subset_rows: number; n_labels: number; implementations: Record<Impl, NestedImpl>; gap_bins_reference: GapBin[] }>;
}
export interface Toggle { setting: string; coverage: number; delta: number; discordant: number }
export interface LadderDesign { first: number; second: number; gap: number; discordant: number; largest_single_toggle: string; toggles: Record<"weights" | "clip" | "edges", Toggle> }
export interface Ladder { target: string; trials: number; designs: Record<"V1" | "V2", LadderDesign> }
export interface PoolSummary { of: number; strat_covered: number; strat_mean_width: number; rms_ratio: number }
export interface Claim { id: string; text: string; label: string; display_values: string[] }
export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  validations: string[];
  rules: Record<string, string>;
  claims: Claim[];
  targets: Target[];
  audit_systems: { name: string; paper_system: boolean; in_cohort: boolean; designs: Audit }[];
  pools: Record<string, Record<"evaluation_17" | "non_reranked_15", PoolSummary>>;
  bootstrap: Record<string, { B: number; count17: Record<string, number> }>;
  audit_verdict: string;
  nested: Nested;
  ladder: Ladder;
  budget: Record<CheckSize, { budget_labels: number; aggregate: Record<"first" | "paper", BudgetAggregate> }>;
  sweep: { grid: number[]; trials_per_system: number; estimators: Record<"first" | "paper" | "glide", SweepEstimator> };
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as StudyData;
  if (data.schema !== 4 || !Array.isArray(data.claims) || !Array.isArray(data.targets) || data.targets.length === 0 || !Array.isArray(data.audit_systems) || !data.nested?.configs || !data.ladder?.designs || !data.budget?.["50"] || !data.sweep?.estimators) throw new Error("unexpected data shape");
  return data;
}

export function claim(data: StudyData, id: string): Claim {
  const c = data.claims.find((x) => x.id === id);
  if (!c) throw new Error(`claim ${id} missing`);
  return c;
}
