import "@fontsource-variable/big-shoulders/index.css";
import "@fontsource-variable/literata/index.css";
import "./base.css";
import "./site.css";
import { startApp } from "./app";
import { drawAccept, drawAudit, drawBoot, drawBudget, drawDesign, drawErrors, drawLadder, drawNested, drawPools, drawSweep, fmt } from "./charts";
import { claim, loadData, type CheckSize, type NestedConfig, type StudyData } from "./data";

const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const main = document.querySelector<HTMLElement>("#main")!;
const loading = document.querySelector<HTMLElement>("#loading")!;
// The footer shows with the content (or the error), so it never jumps down the page while data loads.
const footer = document.querySelector<HTMLElement>("#closing")!;
let started = false;
let impl: "prod" | "indep" = "indep";
let nestedCfg: NestedConfig = "matched_fractions";
let checkSize: CheckSize = "50";

function fillClaims(data: StudyData): void {
  document.querySelectorAll<HTMLElement>("[data-claim]").forEach((node) => {
    const c = claim(data, node.dataset.claim!);
    node.textContent = c.text + " ";
    const tag = document.createElement("span");
    tag.className = "evidence";
    tag.textContent = `${c.id}, ${c.label}`;
    node.appendChild(tag);
  });
}

function fillTable(data: StudyData): void {
  const body = document.querySelector<HTMLTableSectionElement>("#rail-table tbody")!;
  body.replaceChildren(...data.targets.map((t) => {
    const a = t.rules.primary_all_sources_K5.strat, n = t.rules.no_judge_reranked_sources_K5.strat;
    const tr = document.createElement("tr");
    for (const v of [t.name, fmt(t.truth), `${fmt(a.lo)} to ${fmt(a.hi)}`, a.covers ? "yes" : "no", `${fmt(n.lo)} to ${fmt(n.hi)}`, n.covers ? "yes" : "no"]) {
      const td = document.createElement("td");
      td.textContent = v;
      tr.appendChild(td);
    }
    return tr;
  }));
}

// The saved example under the rail: a system the judge did not rerank whose coverage turns on the source pool.
function fillExample(data: StudyData): void {
  const t = data.targets.find((x) => !x.judge_reranked && x.rules.primary_all_sources_K5.strat.covers && !x.rules.no_judge_reranked_sources_K5.strat.covers);
  const node = document.querySelector<HTMLElement>("#rail-example")!;
  node.textContent = t ? `Saved example: ${t.name} is covered with all 18 other systems as sources and missed without the two judge-reranked ones.` : "";
}

function drawAll(data: StudyData): void {
  const controlWidth = data.targets.reduce((s, t) => s + t.control_300.mean_width, 0) / data.targets.length;
  drawPools(document.querySelector<HTMLElement>("#pool-chart")!, data, controlWidth);
  drawBoot(document.querySelector<SVGSVGElement>("#boot")!, data);
  const post3 = data.targets.find((t) => t.name === "Post-3");
  if (post3) drawDesign(document.querySelector<SVGSVGElement>("#design")!, post3);
  drawAudit(document.querySelector<SVGSVGElement>("#auditchart")!, data, impl);
  drawLadder(document.querySelector<SVGSVGElement>("#ladderchart")!, data);
  drawNested(document.querySelector<SVGSVGElement>("#nestedchart")!, data, nestedCfg);
  drawErrors(document.querySelector<SVGSVGElement>("#errors")!, data.targets);
  drawAccept(document.querySelector<SVGSVGElement>("#accept")!, data.targets);
  drawBudget(document.querySelector<SVGSVGElement>("#budgetchart")!, data, checkSize);
  drawSweep(document.querySelector<SVGSVGElement>("#sweepchart")!, data);
}

const phone = window.matchMedia("(max-width: 40rem)");
function render(data: StudyData): void {
  fillClaims(data);
  fillTable(data);
  fillExample(data);
  drawAll(data);
  if (!started) { startApp(data); started = true; }
}

// Toggle groups: one pressed button each; ArrowLeft and ArrowRight move between the buttons of a group.
function wireToggles(data: StudyData): void {
  document.querySelectorAll<HTMLElement>(".toggles").forEach((group) => {
    const buttons = [...group.querySelectorAll<HTMLButtonElement>(".toggle")];
    group.addEventListener("keydown", (e) => {
      const i = buttons.indexOf(document.activeElement as HTMLButtonElement);
      if (i < 0) return;
      const k = ({ ArrowRight: (i + 1) % buttons.length, ArrowLeft: (i - 1 + buttons.length) % buttons.length } as Record<string, number>)[e.key];
      if (k === undefined) return;
      e.preventDefault();
      buttons[k].focus();
    });
  });
  const implGroup = document.querySelector<HTMLElement>('[data-group="impl"]')!;
  implGroup.addEventListener("click", (e) => {
    const b = (e.target as Element).closest<HTMLButtonElement>(".toggle");
    if (!b) return;
    impl = b.dataset.value === "prod" ? "prod" : "indep";
    implGroup.querySelectorAll<HTMLButtonElement>(".toggle").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    drawAudit(document.querySelector<SVGSVGElement>("#auditchart")!, data, impl);
  });
  const nestedGroup = document.querySelector<HTMLElement>('[data-group="nested"]')!;
  nestedGroup.addEventListener("click", (e) => {
    const b = (e.target as Element).closest<HTMLButtonElement>(".toggle");
    if (!b) return;
    nestedCfg = b.dataset.value === "n300" ? "n300" : "matched_fractions";
    nestedGroup.querySelectorAll<HTMLButtonElement>(".toggle").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    drawNested(document.querySelector<SVGSVGElement>("#nestedchart")!, data, nestedCfg);
  });
  const budgetGroup = document.querySelector<HTMLElement>('[data-group="budget"]')!;
  budgetGroup.addEventListener("click", (e) => {
    const b = (e.target as Element).closest<HTMLButtonElement>(".toggle");
    if (!b) return;
    checkSize = b.dataset.value === "100" ? "100" : "50";
    budgetGroup.querySelectorAll<HTMLButtonElement>(".toggle").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    drawBudget(document.querySelector<SVGSVGElement>("#budgetchart")!, data, checkSize);
  });
}

// Mark the nav link of the section on screen.
function watchSections(): void {
  const links = new Map([...document.querySelectorAll<HTMLAnchorElement>(".nav__links a")].map((a) => [a.hash.slice(1), a]));
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      links.forEach((a, id) => (id === e.target.id ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current")));
    }
  }, { rootMargin: "-45% 0px -50% 0px" });
  document.querySelectorAll<HTMLElement>("main > section[id]").forEach((sec) => io.observe(sec));
}

function restoreFragment(): void {
  let id: string;
  try { id = decodeURIComponent(window.location.hash.slice(1)); }
  catch { return; } // A malformed URL fragment must not turn a successful data load into an error.
  if (id) document.getElementById(id)?.scrollIntoView({ block: "start", behavior: "instant" });
}

async function start(): Promise<void> {
  loading.hidden = false;
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    main.classList.add("is-loaded");
    footer.hidden = false;
    render(data);
    wireToggles(data);
    // On a phone the methods section is two screens tall; one open disclosure fills it, so the page keeps its rhythm.
    if (phone.matches) {
      const first = document.querySelector<HTMLDetailsElement>("#methods details");
      if (first) first.open = true;
    }
    let timer: number | undefined;
    window.addEventListener("resize", () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => { drawAll(data); document.dispatchEvent(new Event("charts:resize")); }, 150);
    });
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
    // Gone once the data is in, so the page's first section is the hero; a failed load keeps it for Retry.
    loading.remove();
    watchSections();
    // The hero enters once, after the content is on the page; data-ready marks the settled page.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      document.documentElement.classList.add("m-enter-done");
      window.setTimeout(() => {
        void document.fonts.ready.then(() => {
          restoreFragment();
          main.setAttribute("data-ready", "");
        });
      }, reducedMotion() ? 0 : 450);
    }));
    // The dealt statement moment (tasteskill, MIT) runs from its own files in public/kit.
    import(/* @vite-ignore */ new URL("kit/moments/moments.js", document.baseURI).href).catch(() => undefined);
  } catch {
    main.removeAttribute("data-ready");
    main.classList.remove("is-loaded");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
    footer.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
