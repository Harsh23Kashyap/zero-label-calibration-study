import type { AuditCell, CheckSize, NestedConfig, StudyData, Target } from "./data";

const NS = "http://www.w3.org/2000/svg";
const MISS_ICON = '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>';

function el(name: string, attrs: Record<string, string | number>, parent?: Element, text?: string): SVGElement {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  parent?.appendChild(node);
  return node;
}

export const fmt = (v: number, d = 3) => v.toFixed(d);
export const POOL_NAME: Record<string, string> = {
  primary_all_sources_K5: "All 18 other systems",
  no_judge_reranked_sources_K5: "Without the two reranked",
  family_blocked: "Family-blocked",
  family_blocked_no_reranked: "Family-blocked, without reranked",
  all_sources_K10: "All 18, ten bins",
};

// Draw at the rendered width so 14px labels stay 14px. Under NARROW the row charts stack each name above its marks, so
// every row and every label fits the screen without sideways scrolling.
const NARROW = 520;
const avail = (svg: SVGSVGElement) => Math.round(svg.parentElement?.clientWidth || 720);
function size(svg: SVGSVGElement, H: number, min = 320): number {
  const W = Math.max(min, avail(svg));
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("width", String(W));
  svg.setAttribute("height", String(H));
  return W;
}

function missIcon(parent: Element, x: number, y: number): void {
  const icon = el("svg", { x, y: y - 7, width: 14, height: 14, viewBox: "0 0 24 24", class: "rail__miss" }, parent);
  icon.innerHTML = MISS_ICON;
}

function xGrid(svg: SVGSVGElement, x: (v: number) => number, ticks: number[], top: number, bottom: number, label: (v: number) => string): void {
  const grid = el("g", { class: "rail__grid" }, svg);
  for (const v of ticks) {
    el("line", { x1: x(v), x2: x(v), y1: top, y2: bottom }, grid);
    // a tick at the left edge of a narrow chart anchors at its start so the first digit is not clipped
    el("text", { x: x(v), y: bottom + 18, "text-anchor": x(v) < 20 ? "start" : "middle", class: "rail__tick" }, grid, label(v));
  }
}

// The signature: one row per held-out system, the interval under all sources as an outlined bar, the interval without
// the two judge-reranked sources as a solid bar under it, and the 1,000-label human rate as an ink tick across both.
export function drawRail(svg: SVGSVGElement, targets: Target[], selected?: string): void {
  svg.replaceChildren();
  const rows = [...targets].sort((a, b) => a.truth - b.truth);
  const narrow = avail(svg) < NARROW;
  const left = narrow ? 8 : 196, right = 112, rowH = narrow ? 40 : 28, top = 8, axisH = 40;
  const H = top + rows.length * rowH + axisH;
  const W = size(svg, H);
  const lo = 0.15, hi = 0.85;
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  xGrid(svg, x, [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8], top, top + rows.length * rowH, (v) => v.toFixed(1));
  el("text", { x: left, y: H - 4, class: "rail__axis" }, svg, "Human attribution rate");
  rows.forEach((t, i) => {
    const all = t.rules.primary_all_sources_K5.strat, nr = t.rules.no_judge_reranked_sources_K5.strat;
    const y0 = top + i * rowH, mid = y0 + (narrow ? 28 : rowH / 2);
    const misses = Number(!all.covers) + Number(!nr.covers);
    const g = el("g", { class: `rail__row${misses ? " is-miss" : ""}${t.name === selected ? " is-selected" : ""}`, "data-name": t.name }, svg);
    el("rect", { x: 0, y: y0, width: W, height: rowH, class: "rail__band" }, g);
    if (narrow) el("text", { x: left, y: y0 + 14, class: "rail__name" }, g, t.name);
    else el("text", { x: left - 12, y: mid + 4, "text-anchor": "end", class: "rail__name" }, g, t.name);
    el("rect", { x: x(all.lo), y: mid - 8, width: Math.max(2, x(all.hi) - x(all.lo)), height: 6, rx: 3, class: "rail__bar rail__bar--wide" }, g);
    el("rect", { x: x(nr.lo), y: mid + 2, width: Math.max(2, x(nr.hi) - x(nr.lo)), height: 6, rx: 3, class: "rail__bar rail__bar--strat" }, g);
    el("line", { x1: x(t.truth), x2: x(t.truth), y1: mid - 11, y2: mid + 11, class: "rail__truth" }, g);
    if (!all.covers) missIcon(g, x(all.hi) + 6, mid - 5);
    if (!nr.covers) missIcon(g, x(nr.hi) + 6, mid + 5);
    if (misses) el("text", { x: W - right + 24, y: mid + 4, class: "rail__misslabel" }, g, misses === 2 ? "both missed" : "missed");
  });
}

// Coverage and width as a pair for each source pool: two small charts on their own scales, never one dual axis.
export function drawPools(host: HTMLElement, data: StudyData, controlWidth: number): void {
  const order = ["primary_all_sources_K5", "no_judge_reranked_sources_K5", "family_blocked", "family_blocked_no_reranked"];
  const rows = order.map((k) => ({ label: POOL_NAME[k], ...data.pools[k].non_reranked_15 }));
  host.replaceChildren();
  const panel = (title: string, max: number, value: (r: (typeof rows)[number]) => number, text: (r: (typeof rows)[number]) => string, ref?: { v: number; label: string }) => {
    const box = document.createElement("div");
    box.className = "cmp__panel";
    const h = document.createElement("p");
    h.className = "cmp__h";
    h.textContent = title;
    box.appendChild(h);
    const W = Math.max(320, Math.round(host.clientWidth || 560)), rowH = W < 520 ? 40 : 48, top = ref ? 24 : 0, H = top + rows.length * rowH + 8;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "cmp__svg", "aria-hidden": "true" }) as SVGSVGElement;
    const x = (v: number) => (v / max) * (W - 96);
    if (ref) {
      el("line", { x1: x(ref.v), x2: x(ref.v), y1: 18, y2: H, class: "cmp__ref" }, svg);
      // Under 520px the label starts on the left line so it never runs past the screen.
      const lx = W < 520 ? 0 : Math.min(x(ref.v), W - 8);
      el("text", { x: lx, y: 14, "text-anchor": W >= 520 && x(ref.v) > W - 200 ? "end" : "start", class: "cmp__label" }, svg, ref.label);
    }
    rows.forEach((r, i) => {
      const y = top + i * rowH;
      el("text", { x: 0, y: y + 16, class: "cmp__label" }, svg, r.label);
      el("rect", { x: 0, y: y + 24, width: Math.max(4, x(value(r))), height: 12, rx: 4, class: "cmp__bar cmp__bar--strat" }, svg);
      const tx = ref !== undefined && Math.abs(x(value(r)) - x(ref.v)) < 48 ? Math.max(x(value(r)), x(ref.v)) + 8 : x(value(r)) + 8;
      el("text", { x: tx, y: y + 35, class: "cmp__value" }, svg, text(r));
    });
    box.appendChild(svg);
    const list = document.createElement("ul");
    list.className = "visually-hidden";
    rows.forEach((r) => { const li = document.createElement("li"); li.textContent = `${r.label}: ${text(r)}`; list.appendChild(li); });
    box.appendChild(list);
    host.appendChild(box);
  };
  panel("Targets covered, of the 15 the judge did not rerank", 15, (r) => r.strat_covered, (r) => `${r.strat_covered} of ${r.of}`);
  panel("Mean interval width on the same 15 targets", 0.2, (r) => r.strat_mean_width, (r) => fmt(r.strat_mean_width),
    { v: controlWidth, label: `Within-system StratPPI, 300 labels: ${fmt(controlWidth)}` });
}

// Question-level bootstrap: for each pool, how many of the 10,000 resamples covered 12, 13, 14, 15 or 16 of the 17 targets.
export function drawBoot(svg: SVGSVGElement, data: StudyData): void {
  svg.replaceChildren();
  const order = ["primary_all_sources_K5", "no_judge_reranked_sources_K5", "family_blocked"];
  const counts = [12, 13, 14, 15, 16];
  const narrow = avail(svg) < NARROW;
  const left = narrow ? 8 : 196, right = 16, rowH = narrow ? 112 : 88, top = 8, axisH = 44;
  const H = top + order.length * rowH + axisH;
  const W = size(svg, H);
  const slot = (W - left - right) / counts.length;
  const cx = (k: number) => left + slot * (k + 0.5);
  const grid = el("g", { class: "rail__grid" }, svg);
  counts.forEach((c, k) => el("text", { x: cx(k), y: top + order.length * rowH + 18, "text-anchor": "middle", class: "rail__tick" }, grid, `${c} of 17`));
  el("text", { x: narrow ? 8 : left, y: H - 4, class: "rail__axis" }, svg, "Targets covered in a resample");
  order.forEach((rule, i) => {
    const b = data.bootstrap[rule];
    const y0 = top + i * rowH, base = y0 + rowH - 12, barMax = narrow ? 48 : 52;
    el("line", { x1: left, x2: W - right, y1: base, y2: base, class: "boot__base" }, svg);
    if (narrow) el("text", { x: left, y: y0 + 14, class: "rail__name" }, svg, POOL_NAME[rule]);
    else el("text", { x: left - 12, y: base - 4, "text-anchor": "end", class: "rail__name" }, svg, POOL_NAME[rule]);
    counts.forEach((c, k) => {
      const n = b.count17[String(c)] ?? 0;
      if (!n) return;
      const h = Math.max(2, (n / b.B) * barMax);
      el("rect", { x: cx(k) - Math.min(28, slot / 3), y: base - h, width: Math.min(56, (slot * 2) / 3), height: h, rx: 2, class: "boot__bar" }, svg);
      el("text", { x: cx(k), y: base - h - 6, "text-anchor": "middle", class: "boot__value" }, svg, n.toLocaleString("en-US"));
    });
  });
}

type Design = "v1" | "v2";
const DESIGN_NAME: Record<Design, string> = { v1: "Mismatched design", v2: "Matched design" };

function coverageAxis(svg: SVGSVGElement, x: (v: number) => number, top: number, bottom: number, ticks = [0.86, 0.88, 0.9, 0.92, 0.94, 0.96, 0.98, 1.0]): void {
  xGrid(svg, x, ticks, top, bottom, (v) => v.toFixed(2));
  el("line", { x1: x(0.95), x2: x(0.95), y1: top - 4, y2: bottom, class: "cmp__ref" }, svg);
}

function marker(parent: Element, design: Design, cx: number, cy: number): void {
  if (design === "v1") el("circle", { cx, cy, r: 5, class: "dz__v1" }, parent);
  else el("rect", { x: cx - 4.5, y: cy - 4.5, width: 9, height: 9, rx: 1, class: "dz__v2" }, parent);
}

// Post-3 in the control: four coverages (two designs, two implementations), each with its simultaneous 95% interval.
export function drawDesign(svg: SVGSVGElement, t: Target): void {
  svg.replaceChildren();
  const rows: { label: string; design: Design; cell: AuditCell }[] = [
    { label: "Mismatched design, first implementation", design: "v1", cell: t.audit.v1_prod },
    { label: "Mismatched design, second implementation", design: "v1", cell: t.audit.v1_indep },
    { label: "Matched design, first implementation", design: "v2", cell: t.audit.v2_prod },
    { label: "Matched design, second implementation", design: "v2", cell: t.audit.v2_indep },
  ];
  const narrow = avail(svg) < 640;
  const left = narrow ? 8 : 272, right = 24, rowH = narrow ? 52 : 44, top = 28, axisH = 44;
  const H = top + rows.length * rowH + axisH;
  const W = size(svg, H);
  const lo = 0.85, hi = 1.0;
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  coverageAxis(svg, x, top, top + rows.length * rowH);
  el("text", { x: x(0.95) + 6, y: 16, class: "cmp__label" }, svg, "Nominal 0.95");
  el("text", { x: narrow ? 8 : left, y: H - 4, class: "rail__axis" }, svg, "Share of draws whose interval covers the truth");
  rows.forEach((r, i) => {
    const y0 = top + i * rowH, mid = y0 + (narrow ? 34 : rowH / 2);
    if (narrow) el("text", { x: left, y: y0 + 16, class: "rail__name" }, svg, r.label);
    else el("text", { x: left - 12, y: mid + 4, "text-anchor": "end", class: "rail__name" }, svg, r.label);
    el("line", { x1: x(r.cell.lo), x2: x(r.cell.hi), y1: mid, y2: mid, class: "dz__ci" }, svg);
    marker(svg, r.design, x(r.cell.coverage), mid);
    if (r.cell.below_nominal) missIcon(svg, x(r.cell.hi) + 8, mid);
  });
}

// The audit on 19 systems: for the chosen implementation, each system's coverage under both designs.
export function drawAudit(svg: SVGSVGElement, data: StudyData, impl: "prod" | "indep"): void {
  svg.replaceChildren();
  const k1 = `v1_${impl}` as const, k2 = `v2_${impl}` as const;
  const rows = [...data.audit_systems].sort((a, b) => a.designs[k1].coverage - b.designs[k1].coverage);
  const narrow = avail(svg) < NARROW;
  const left = narrow ? 8 : 196, right = 24, rowH = narrow ? 26 : 24, top = 28, axisH = 44;
  const H = top + rows.length * rowH + axisH;
  const W = size(svg, H);
  const lo = 0.85, hi = 1.0;
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  coverageAxis(svg, x, top, top + rows.length * rowH);
  el("text", { x: x(0.95) + 6, y: 16, class: "cmp__label" }, svg, "Nominal 0.95");
  el("text", { x: narrow ? 8 : left, y: H - 4, class: "rail__axis" }, svg, "Share of draws whose interval covers the truth");
  rows.forEach((s, i) => {
    const y0 = top + i * rowH, mid = y0 + (narrow ? 22 : rowH / 2);
    const name = s.paper_system ? `${s.name} (benchmark)` : s.name;
    if (narrow) el("text", { x: left, y: y0 + 13, class: "rail__name" }, svg, name);
    else el("text", { x: left - 12, y: mid + 4, "text-anchor": "end", class: "rail__name" }, svg, name);
    for (const [key, design] of [[k1, "v1"], [k2, "v2"]] as const) {
      const c = s.designs[key];
      el("line", { x1: x(c.lo), x2: x(c.hi), y1: mid, y2: mid, class: `dz__ci dz__ci--${design}` }, svg);
      marker(svg, design, x(c.coverage), mid);
    }
    const below = s.designs[k1].below_nominal || s.designs[k2].below_nominal;
    if (below) missIcon(svg, Math.min(W - 16, x(Math.min(s.designs[k1].lo, s.designs[k2].lo)) - 20), mid);
  });
  svg.setAttribute("aria-description", `${DESIGN_NAME.v1} and ${DESIGN_NAME.v2.toLowerCase()} for the ${impl === "indep" ? "second" : "first"} implementation`);
}

// AMENDMENT-3 ladder on Post-3's replayed 300-label draws: the first implementation, each single switch from it, and the second.
const TOGGLE_NAME: Record<string, string> = { clip: "Lambda clipping off only", edges: "Population bin edges only", weights: "Population stratum weights only" };
export function drawLadder(svg: SVGSVGElement, data: StudyData): void {
  svg.replaceChildren();
  const groups = (["V1", "V2"] as const).map((k) => {
    const d = data.ladder.designs[k];
    return { design: (k === "V1" ? "v1" : "v2") as Design, title: k === "V1" ? "Mismatched design" : "Matched design", rows: [
      { label: "First implementation", v: d.first, strong: true },
      ...(["clip", "edges", "weights"] as const).map((t) => ({ label: TOGGLE_NAME[t], v: d.toggles[t].coverage, strong: false })),
      { label: "Second implementation", v: d.second, strong: true },
    ] };
  });
  const narrow = avail(svg) < 640;
  const left = narrow ? 8 : 272, right = 24, rowH = narrow ? 44 : 28, headH = 32, top = 28, axisH = 44;
  const n = groups.reduce((a, g) => a + g.rows.length, 0);
  const H = top + groups.length * headH + n * rowH + axisH;
  const W = size(svg, H);
  const lo = 0.86, hi = 1.0;
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  const bottom = H - axisH;
  coverageAxis(svg, x, top, bottom, [0.86, 0.9, 0.94, 0.98]);
  el("text", { x: x(0.95) + 6, y: 16, class: "cmp__label" }, svg, "Nominal 0.95");
  el("text", { x: narrow ? 8 : left, y: H - 4, class: "rail__axis" }, svg, narrow ? "Share of 5,000 draws covering the truth" : "Share of the 5,000 replayed draws whose interval covers the truth");
  let y = top;
  for (const g of groups) {
    el("text", { x: narrow ? left : 8, y: y + 22, class: "rail__name ladder__head" }, svg, g.title);
    y += headH;
    for (const r of g.rows) {
      const mid = y + (narrow ? 32 : rowH / 2);
      if (narrow) el("text", { x: left, y: y + 14, class: `rail__name${r.strong ? "" : " ladder__step"}` }, svg, r.label);
      else el("text", { x: left - 12, y: mid + 4, "text-anchor": "end", class: `rail__name${r.strong ? "" : " ladder__step"}` }, svg, r.label);
      el("line", { x1: x(g.rows[0].v), x2: x(r.v), y1: mid, y2: mid, class: "dz__ci" }, svg);
      marker(svg, g.design, x(r.v), mid);
      el("text", { x: Math.min(W - 48, x(r.v) + 10), y: mid + 4, class: "boot__value" }, svg, fmt(r.v, 4));
      y += rowH;
    }
  }
}

// AMENDMENT-3 nested audit: the reference implementation's coverage by how far the subset's score mean sits from the
// population's (score-gap z), scored against the subset truth (circle) and the population truth (square).
const BIN_NAME: Record<string, string> = { "(-inf, -1.96]": "z at most -1.96", "(-1.96, -1.0]": "z from -1.96 to -1", "(-1.0, 1.0]": "z from -1 to 1", "(1.0, 1.96]": "z from 1 to 1.96", "(1.96, inf]": "z above 1.96" };
export function drawNested(svg: SVGSVGElement, data: StudyData, cfg: NestedConfig): void {
  svg.replaceChildren();
  const c = data.nested.configs[cfg];
  const narrow = avail(svg) < 640;
  const left = narrow ? 8 : 272, right = 24, rowH = 44, top = 28, axisH = 44;
  const rows = c.gap_bins_reference;
  const H = top + rows.length * rowH + axisH;
  const W = size(svg, H);
  const lo = 0.75, hi = 1.0;
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  coverageAxis(svg, x, top, top + rows.length * rowH, [0.75, 0.8, 0.85, 0.9, 0.95, 1.0]);
  el("text", { x: x(0.95) - 6, y: 16, "text-anchor": "end", class: "cmp__label" }, svg, "Nominal 0.95");
  el("text", { x: narrow ? 8 : left, y: H - 4, class: "rail__axis" }, svg, "Share of draws whose interval covers the truth");
  rows.forEach((b, i) => {
    const y0 = top + i * rowH, mid = y0 + (narrow ? 34 : rowH / 2);
    const label = `${BIN_NAME[b.bin] ?? b.bin}, ${b.pairs.toLocaleString("en-US")} pairs`;
    if (narrow) el("text", { x: left, y: y0 + 16, class: "rail__name" }, svg, label);
    else el("text", { x: left - 12, y: mid + 4, "text-anchor": "end", class: "rail__name" }, svg, label);
    el("line", { x1: x(b.cov_subset_truth), x2: x(b.cov_population_truth), y1: mid, y2: mid, class: "dz__ci" }, svg);
    marker(svg, "v1", x(b.cov_subset_truth), mid);
    marker(svg, "v2", x(b.cov_population_truth), mid);
  });
  svg.setAttribute("aria-description", `${c.n_labels} labels from ${c.subset_rows}-row subsets of ${c.population_rows} rows, reference implementation`);
}

export function drawErrors(svg: SVGSVGElement, targets: Target[]): void {
  svg.replaceChildren();
  const rows = targets.map((t) => ({ t, e: t.rules.primary_all_sources_K5.strat.estimate - t.truth })).sort((a, b) => a.e - b.e);
  const H = avail(svg) >= 560 ? 480 : 320, left = 48, right = 16, top = 16, bottom = 60;
  const W = size(svg, H);
  const lo = -0.06, hi = 0.14;
  const y = (v: number) => top + ((hi - v) / (hi - lo)) * (H - top - bottom);
  const step = (W - left - right) / rows.length;
  const grid = el("g", { class: "rail__grid" }, svg);
  for (const v of [-0.05, 0, 0.05, 0.1]) {
    el("line", { x1: left, x2: W - right, y1: y(v), y2: y(v), class: v === 0 ? "zero" : "" }, grid);
    el("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end", class: "rail__tick" }, grid, (v > 0 ? "+" : "") + v.toFixed(2));
  }
  rows.forEach(({ t, e }, i) => {
    const cx = left + step * i + step / 2;
    el("line", { x1: cx, x2: cx, y1: y(0), y2: y(e), class: `err__stem${t.judge_reranked ? " is-reranked" : ""}` }, svg);
    el("circle", { cx, cy: y(e), r: 5, class: `err__dot${t.judge_reranked ? " is-reranked" : ""}` }, svg);
    if (t.judge_reranked) el("text", { x: cx - 8, y: y(e) + 4, "text-anchor": "end", class: "err__label" }, svg, `${t.name} ${e > 0 ? "+" : ""}${fmt(e)}`);
  });
  if (W < 560) {
    el("text", { x: left, y: H - 28, class: "rail__axis" }, svg, "Held-out systems, sorted by error;");
    el("text", { x: left, y: H - 8, class: "rail__axis" }, svg, "the two judge-reranked systems are labelled");
  } else el("text", { x: left, y: H - 20, class: "rail__axis" }, svg, "Held-out systems, sorted by error; the two judge-reranked systems are labelled");
}

export function drawAccept(svg: SVGSVGElement, targets: Target[]): void {
  svg.replaceChildren();
  const rows = [...targets].sort((a, b) => a.check["50"].accept_rate - b.check["50"].accept_rate);
  const narrow = avail(svg) < NARROW;
  const note = (t: Target) => t.judge_reranked && t.check["50"].accept_rate < 0.5;
  const text = (t: Target) => `${(t.check["50"].accept_rate * 100).toFixed(1)}% at 50, ${(t.check["100"].accept_rate * 100).toFixed(1)}% at 100`;
  // narrow: the name above the dots, and a reranked row's note on a line of its own under them
  const left = narrow ? 8 : 196, right = narrow ? 16 : 56, rowH = narrow ? 36 : 20, top = 8, axisH = 40;
  const ys: number[] = [];
  let acc = top;
  for (const t of rows) { ys.push(acc); acc += rowH + (narrow && note(t) ? 20 : 0); }
  const H = acc + axisH;
  const W = size(svg, H);
  const x = (v: number) => left + v * (W - left - right);
  const grid = el("g", { class: "rail__grid" }, svg);
  for (const v of [0, 0.25, 0.5, 0.75, 1]) {
    el("line", { x1: x(v), x2: x(v), y1: top, y2: acc }, grid);
    el("text", { x: x(v), y: acc + 18, "text-anchor": v === 0 && narrow ? "start" : v === 1 && narrow ? "end" : "middle", class: "rail__tick" }, grid, `${Math.round(v * 100)}%`);
  }
  el("text", { x: narrow ? W / 2 : left, y: H - 4, "text-anchor": narrow ? "middle" : "start", class: "rail__axis" }, svg, "Share of trials accepted");
  rows.forEach((t, i) => {
    const yy = ys[i] + (narrow ? 26 : rowH / 2);
    const a50 = t.check["50"].accept_rate, a100 = t.check["100"].accept_rate;
    if (narrow) el("text", { x: left, y: ys[i] + 15, class: "rail__name" }, svg, t.name);
    else el("text", { x: left - 12, y: yy + 4, "text-anchor": "end", class: "rail__name" }, svg, t.name);
    el("line", { x1: x(Math.min(a50, a100)), x2: x(Math.max(a50, a100)), y1: yy, y2: yy, class: "acc__link" }, svg);
    el("circle", { cx: x(a50), cy: yy, r: 5, class: "acc__dot acc__dot--50" }, svg);
    el("rect", { x: x(a100) - 4.5, y: yy - 4.5, width: 9, height: 9, rx: 2, class: "acc__dot acc__dot--100" }, svg);
    if (note(t)) {
      if (narrow) el("text", { x: left, y: yy + 24, class: "err__label" }, svg, text(t));
      else el("text", { x: x(Math.max(a50, a100)) + 10, y: yy + 4, class: "err__label" }, svg, text(t));
    }
  });
}

// The application's exhibit: one system's interval under every source pool for the chosen method, the chosen pool ringed.
export function drawSystem(svg: SVGSVGElement, t: Target, rules: string[], method: "strat" | "unstrat", chosen: string): void {
  svg.replaceChildren();
  const ivs = rules.map((r) => t.rules[r][method]);
  const lo = Math.floor((Math.min(t.truth, ...ivs.map((v) => v.lo)) - 0.02) * 20) / 20;
  const hi = Math.ceil((Math.max(t.truth, ...ivs.map((v) => v.hi)) + 0.02) * 20) / 20;
  const narrow = avail(svg) < 640;
  const left = narrow ? 8 : 232, right = 32, rowH = narrow ? 40 : 28, top = 8, axisH = 40;
  const H = top + rules.length * rowH + axisH;
  const W = size(svg, H, 280);
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  const ticks: number[] = [];
  for (let v = lo; v <= hi + 1e-9; v += 0.05) ticks.push(Math.round(v * 100) / 100);
  const labelTicks = [ticks[0]];
  const lastTick = ticks[ticks.length - 1];
  for (const v of ticks.slice(1, -1)) {
    if (x(v) - x(labelTicks[labelTicks.length - 1]) >= 48 && x(lastTick) - x(v) >= 48) labelTicks.push(v);
  }
  labelTicks.push(lastTick);
  xGrid(svg, x, labelTicks, top, top + rules.length * rowH, (v) => v.toFixed(2));
  el("text", { x: left, y: H - 4, class: "rail__axis" }, svg, "Human attribution rate");
  rules.forEach((r, i) => {
    const iv = t.rules[r][method];
    const y0 = top + i * rowH, mid = y0 + (narrow ? 28 : rowH / 2);
    const g = el("g", { class: `rail__row${r === chosen ? " is-selected" : ""}` }, svg);
    el("rect", { x: 0, y: y0, width: W, height: rowH, class: "rail__band" }, g);
    if (narrow) el("text", { x: left, y: y0 + 14, class: "rail__name" }, g, POOL_NAME[r]);
    else el("text", { x: left - 12, y: mid + 4, "text-anchor": "end", class: "rail__name" }, g, POOL_NAME[r]);
    el("rect", { x: x(iv.lo), y: mid - 4, width: Math.max(2, x(iv.hi) - x(iv.lo)), height: 8, rx: 4, class: `rail__bar rail__bar--${method}` }, g);
    if (!iv.covers) missIcon(g, Math.min(W - 16, x(iv.hi) + 6), mid);
  });
  if (narrow) {
    rules.forEach((_, i) => {
      const mid = top + i * rowH + 28;
      el("line", { x1: x(t.truth), x2: x(t.truth), y1: mid - 8, y2: mid + 8, class: "rail__truth" }, svg);
    });
  } else el("line", { x1: x(t.truth), x2: x(t.truth), y1: top, y2: top + rules.length * rowH, class: "rail__truth" }, svg);
}

// AMENDMENT-5 P2: for each target, the check-then-act fallback and within-system StratPPI given the same mean label
// budget (76 or 126), first implementation, each with its Clopper-Pearson interval over 5,000 replayed trials.
export function drawBudget(svg: SVGSVGElement, data: StudyData, m: CheckSize): void {
  svg.replaceChildren();
  const rows = [...data.targets].sort((a, b) => a.budget[m].fallback.coverage - b.budget[m].fallback.coverage);
  const narrow = avail(svg) < NARROW;
  const left = narrow ? 8 : 196, right = 24, rowH = narrow ? 28 : 24, top = 28, axisH = 44;
  const H = top + rows.length * rowH + axisH;
  const W = size(svg, H);
  const lo = 0.6, hi = 1.0;
  const x = (v: number) => left + ((v - lo) / (hi - lo)) * (W - left - right);
  coverageAxis(svg, x, top, top + rows.length * rowH, [0.6, 0.7, 0.8, 0.9, 1.0]);
  el("text", { x: x(0.95) - 6, y: 16, "text-anchor": "end", class: "cmp__label" }, svg, "Nominal 0.95");
  el("text", { x: narrow ? 8 : left, y: H - 4, class: "rail__axis" }, svg, "Share of 5,000 trials covering the truth");
  rows.forEach((t, i) => {
    const y0 = top + i * rowH, mid = y0 + (narrow ? 22 : rowH / 2);
    const f = t.budget[m].fallback, b = t.budget[m].budget_matched;
    if (narrow) el("text", { x: left, y: y0 + 13, class: "rail__name" }, svg, t.name);
    else el("text", { x: left - 12, y: mid + 4, "text-anchor": "end", class: "rail__name" }, svg, t.name);
    el("line", { x1: x(f.coverage), x2: x(b.coverage), y1: mid, y2: mid, class: "acc__link" }, svg);
    for (const [c, kind] of [[f, "fallback"], [b, "budget"]] as const) {
      el("line", { x1: x(c.lo), x2: x(c.hi), y1: mid, y2: mid, class: `bud__ci bud__ci--${kind}` }, svg);
      el("circle", { cx: x(c.coverage), cy: mid, r: 5, class: kind === "fallback" ? "bud__fallback" : "bud__budget" }, svg);
    }
    // The one target far below the rest gets its value in words: on the name line on a phone, above its row on a desktop.
    if (f.hi < 0.95 && f.coverage < 0.8) {
      if (narrow) el("text", { x: W - right, y: y0 + 13, "text-anchor": "end", class: "err__label" }, svg, `fallback ${fmt(f.coverage)}`);
      else el("text", { x: x(f.coverage) + 10, y: y0 - 2, class: "err__label" }, svg, `fallback ${fmt(f.coverage)}`);
    }
  });
  svg.setAttribute("aria-description", `${m}-label check against StratPPI at ${data.budget[m].budget_labels} labels, first implementation`);
}

// AMENDMENT-5 P3: pooled coverage over the 19 systems against the matched truth at each label count, for the paper's
// weighting convention and the first implementation; each point carries its Clopper-Pearson interval.
const SWEEP_NAME: Record<"paper" | "first", string> = { paper: "Paper corner", first: "First implementation" };
export function drawSweep(svg: SVGSVGElement, data: StudyData): void {
  svg.replaceChildren();
  const grid = data.sweep.grid;
  const narrow = avail(svg) < NARROW;
  const left = 56, right = narrow ? 16 : 32, top = 28, bottom = 64;
  const H = narrow ? 400 : 480;
  const W = size(svg, H);
  const lo = 0.74, hi = 1.0;
  const y = (v: number) => top + ((hi - v) / (hi - lo)) * (H - top - bottom);
  const step = (W - left - right) / (grid.length - 1);
  const x = (i: number) => left + i * step;
  const g = el("g", { class: "rail__grid" }, svg);
  for (const v of [0.75, 0.8, 0.85, 0.9, 0.95, 1.0]) {
    el("line", { x1: left, x2: W - right, y1: y(v), y2: y(v) }, g);
    el("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end", class: "rail__tick" }, g, v.toFixed(2));
  }
  const sparse = W < 420;
  grid.forEach((n, i) => {
    if (sparse && ((i % 2 === 1 && n !== 126 && i !== grid.length - 1) || i === grid.length - 2)) return;
    el("text", { x: x(i), y: H - bottom + 20, "text-anchor": "middle", class: "rail__tick" }, g, String(n));
  });
  el("line", { x1: left, x2: W - right, y1: y(0.95), y2: y(0.95), class: "cmp__ref" }, svg);
  el("text", { x: left + 8, y: y(0.95) - 8, class: "cmp__label" }, svg, "Nominal 0.95");
  el("text", { x: left, y: H - 12, class: "rail__axis" }, svg, narrow ? "Labels drawn per system" : "Labels drawn from each system's 1,000 labeled rows");
  for (const e of ["first", "paper"] as const) {
    const pts = data.sweep.estimators[e].by_n;
    el("polyline", { points: pts.map((p, i) => `${x(i)},${y(p.coverage)}`).join(" "), class: `sw__line sw__line--${e}` }, svg);
    pts.forEach((p, i) => {
      el("line", { x1: x(i), x2: x(i), y1: y(p.hi) - 3, y2: y(p.lo) + 3, class: `sw__ci sw__ci--${e}` }, svg);
      if (e === "paper") el("rect", { x: x(i) - 4.5, y: y(p.coverage) - 4.5, width: 9, height: 9, rx: 1, class: "sw__pt sw__pt--paper" }, svg);
      else el("circle", { cx: x(i), cy: y(p.coverage), r: 5, class: "sw__pt sw__pt--first" }, svg);
    });
  }
  const first = data.sweep.estimators.paper.smallest_n_pooled_upper_ge_095;
  const k = first === null ? -1 : grid.indexOf(first);
  // Two notes in the empty band under the curves, each joined to its point by a thin leader; on a phone they end on the
  // right line in a shorter form so they stay clear of the rising lines at 25 and 50 labels.
  const last = data.sweep.estimators.first.by_n[grid.length - 1];
  const notes: { i: number; v: number; ty: number; text: string }[] = [];
  if (k >= 0) {
    const p = data.sweep.estimators.paper.by_n[k];
    notes.push({ i: k, v: p.coverage, ty: narrow ? 0.86 : 0.92, text: narrow ? `Paper corner at ${first}: ${fmt(p.coverage, 4)}` : `${SWEEP_NAME.paper}, ${first} labels: ${fmt(p.coverage, 4)}` });
  }
  notes.push({ i: grid.length - 1, v: last.coverage, ty: narrow ? 0.83 : 0.89, text: narrow ? `First at ${last.n}: ${fmt(last.coverage, 4)}` : `${SWEEP_NAME.first}, ${last.n} labels: ${fmt(last.coverage, 4)}` });
  notes.forEach((nt, j) => {
    const end = narrow || j === 1;
    const tx = narrow ? W - right : j === 1 ? x(nt.i) + 4 : x(nt.i) - 4;
    el("line", { x1: x(nt.i), x2: narrow ? Math.min(x(nt.i), W - right - 24) : x(nt.i), y1: y(nt.v) + 8, y2: y(nt.ty) - 14, class: "sw__lead" }, svg);
    el("text", { x: tx, y: y(nt.ty), "text-anchor": end ? "end" : "start", class: "err__label" }, svg, nt.text);
  });
}
