import { drawRail, drawSystem, fmt, POOL_NAME } from "./charts";
import type { StudyData, Target } from "./data";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

const PREFS_KEY = "stratppi-zero-label-prefs";
type Method = "strat" | "unstrat";
interface Prefs { system: string; method: Method; rule: string }
const METHOD_NAME: Record<Method, string> = { strat: "per-bin correction", unstrat: "single-number correction" };
const RULE_ORDER = ["primary_all_sources_K5", "no_judge_reranked_sources_K5", "family_blocked", "family_blocked_no_reranked", "all_sources_K10"];
const CLAIM_IDS = ["C1", "C2", "C7", "C9", "C10", "C11", "C13", "C17", "C18", "C19", "C24", "C25", "C28", "C29", "C34", "C35", "C37", "C38", "C39"];

const $ = <T extends Element>(sel: string) => document.querySelector<T>(sel)!;
const pct = (v: number) => `${(v * 100).toFixed(1)}%`;

function setGroup(group: string, value: string): void {
  document.querySelectorAll<HTMLButtonElement>(`[data-group="${group}"] .toggle`).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.value === value)));
}

function row(label: string, value: string): string {
  return `<div><dt>${label}</dt><dd>${value}</dd></div>`;
}

export function startApp(data: StudyData): void {
  const select = $<HTMLSelectElement>("#system");
  const ruleSelect = $<HTMLSelectElement>("#rule");
  const evidence = $<HTMLElement>("#evidence");
  const exportBtn = $<HTMLButtonElement>("#export");
  const exportStatus = $<HTMLElement>("#export-status");
  const rail = $<SVGSVGElement>("#rail");
  const names = data.targets.map((t) => t.name);
  const rules = RULE_ORDER.filter((r) => r in data.rules);
  const saved = readPrefs<Prefs>(PREFS_KEY, { system: "", method: "strat", rule: "primary_all_sources_K5" });
  const state: Prefs = {
    system: names.includes(saved.system) ? saved.system : "",
    method: saved.method === "unstrat" ? "unstrat" : "strat",
    rule: rules.includes(saved.rule) ? saved.rule : "primary_all_sources_K5",
  };

  select.replaceChildren(new Option("Choose a system", ""), ...names.map((n) => new Option(n, n)));
  ruleSelect.replaceChildren(...rules.map((r) => new Option(POOL_NAME[r], r)));
  select.value = state.system;
  ruleSelect.value = state.rule;
  select.disabled = false;
  ruleSelect.disabled = false;

  const current = (): Target | undefined => data.targets.find((t) => t.name === state.system);

  function render(): void {
    setGroup("method", state.method);
    drawRail(rail, data.targets, state.system);
    const t = current();
    exportBtn.disabled = !t;
    if (!t) {
      evidence.innerHTML = '<p class="empty">Pick a held-out system to see its interval under each source pool, its control and its label check.</p>';
      return;
    }
    const r = t.rules[state.rule];
    const iv = r[state.method];
    const verdict = iv.covers
      ? '<p class="verdict verdict--ok"><svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m16 9-5.5 5.5L8 12"/></svg>Covered: the 1,000-label human rate lies inside the interval.</p>'
      : '<p class="verdict verdict--miss"><svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/></svg>Missed: the 1,000-label human rate lies outside the interval.</p>';
    const other: Method = state.method === "strat" ? "unstrat" : "strat";
    const o = r[other];
    const a = t.audit;
    const audit = (k: keyof typeof a) => `${fmt(a[k].coverage)}${a[k].below_nominal ? " (below nominal)" : ""}`;
    evidence.innerHTML = `
      <h3 id="result">${t.name}${t.judge_reranked ? ' <span class="tag">reranked by the judge</span>' : ""}</h3>
      ${verdict}
      <p class="chart-title" id="sys-title">${t.name}: zero-label intervals, ${METHOD_NAME[state.method]}, under each source pool</p>
      <div class="scroll-region" role="region" aria-label="Intervals for the chosen system" tabindex="0"><svg id="sys-chart" class="rail" role="img" aria-labelledby="sys-title"></svg></div>
      <dl class="pairs">
        ${row("1,000-label human rate", fmt(t.truth))}
        ${row(`Zero-label estimate, ${METHOD_NAME[state.method]}`, `${fmt(iv.estimate)}, interval ${fmt(iv.lo)} to ${fmt(iv.hi)} (width ${fmt(iv.width)})`)}
        ${row(`Same sources, ${METHOD_NAME[other]}`, `${fmt(o.estimate)}, interval ${fmt(o.lo)} to ${fmt(o.hi)}, ${o.covers ? "covered" : "missed"}`)}
        ${row("Source pool", `${r.n_sources} systems, ${data.rules[state.rule]}`)}
        ${row("Within-system control, 300 labels", `coverage ${fmt(t.control_300.coverage)} over 5,000 trials, mean width ${fmt(t.control_300.mean_width)}`)}
        ${row("Control audit, 10,000 new draws", `mismatched design ${audit("v1_prod")} (first implementation) and ${audit("v1_indep")} (second); matched design ${audit("v2_prod")} and ${audit("v2_indep")}`)}
        ${row("Nested audit, reference, 83 labels", `subset truth ${fmt(t.nested.matched_fractions.cov_subset_truth)}, 1,000-row truth ${fmt(t.nested.matched_fractions.cov_population_truth)}`)}
        ${row("Nested audit, reference, 300 labels", `subset truth ${fmt(t.nested.n300.cov_subset_truth)}, 1,000-row truth ${fmt(t.nested.n300.cov_population_truth)}`)}
        ${row("50-label check", `accepts the borrowed interval in ${pct(t.check["50"].accept_rate)} of trials, coverage ${fmt(t.check["50"].coverage)}`)}
        ${row("100-label check", `accepts it in ${pct(t.check["100"].accept_rate)} of trials, coverage ${fmt(t.check["100"].coverage)}`)}
        ${row(`StratPPI at ${data.budget["50"].budget_labels} labels`, `coverage ${fmt(t.budget["50"].budget_matched.coverage)} on the 50-label check's draws, against ${fmt(t.budget["50"].fallback.coverage)} for the fallback`)}
        ${row(`StratPPI at ${data.budget["100"].budget_labels} labels`, `coverage ${fmt(t.budget["100"].budget_matched.coverage)} on the 100-label check's draws, against ${fmt(t.budget["100"].fallback.coverage)} for the fallback`)}
      </dl>`;
    drawSystem($<SVGSVGElement>("#sys-chart"), t, rules, state.method, state.rule);
  }

  function choose(patch: Partial<Prefs>): void {
    Object.assign(state, patch);
    select.value = state.system;
    ruleSelect.value = state.rule;
    writePrefs(PREFS_KEY, state);
    render();
  }

  select.addEventListener("change", () => choose({ system: select.value }));
  ruleSelect.addEventListener("change", () => choose({ rule: ruleSelect.value }));
  const methodGroup = $<HTMLElement>('[data-group="method"]');
  methodGroup.addEventListener("click", (e) => {
    const b = (e.target as Element).closest<HTMLButtonElement>(".toggle");
    if (b) choose({ method: b.dataset.value as Method });
  });

  rail.addEventListener("click", (e) => {
    const g = (e.target as Element).closest<SVGGElement>(".rail__row");
    if (g?.dataset.name) choose({ system: g.dataset.name });
  });

  exportBtn.addEventListener("click", () => {
    const t = current();
    if (!t) return;
    const r = t.rules[state.rule];
    const file = `stratppi-audit-${t.name.replace(/[^A-Za-z0-9]+/g, "-").toLowerCase()}.json`;
    downloadJson(file, {
      record: "held-out system audit",
      system: t.name,
      method: state.method,
      rule: state.rule,
      truth: t.truth,
      judge_reranked: t.judge_reranked,
      n_sources: r.n_sources,
      interval: r[state.method],
      control_300: t.control_300,
      check: t.check,
      audit: t.audit,
      nested: t.nested,
      budget: t.budget,
    }, data, CLAIM_IDS);
    exportStatus.textContent = `Downloaded ${file}. Check it with tools/check_export.py.`;
  });

  const playBtn = $<HTMLButtonElement>("#play");
  const playLabel = $<HTMLElement>("#play-label");
  const playState = $<HTMLElement>("#playstate");
  const order = [...data.targets].sort((a, b) => a.truth - b.truth).map((t) => t.name);
  let playing = false;
  const playback = new Playback(order.length, 1200, (i) => choose({ system: order[i] }), (s) => {
    playing = s === "playing";
    playState.textContent = s === "playing" ? "Playing" : s === "paused" ? "Playback paused" : "Playback done";
    playLabel.textContent = s === "playing" ? "Pause" : "Step through the systems";
    playBtn.setAttribute("aria-pressed", String(s === "playing"));
  });
  playBtn.addEventListener("click", () => {
    if (playing) playback.pause();
    else playback.play();
  });
  $<HTMLButtonElement>("#restart").addEventListener("click", () => playback.reset());
  const syncReduced = () => { playBtn.hidden = reducedMotion.matches; };
  reducedMotion.addEventListener("change", syncReduced);
  syncReduced();

  document.addEventListener("charts:resize", render);
  render();
}
