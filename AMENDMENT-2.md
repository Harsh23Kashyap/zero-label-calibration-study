# Amendment 2: StratPPI audit, family-blocked transfer, question split and question-level bootstrap

Status: written on 2026-12-10 before the run and sealed with it (results/amendment-2-freeze.json, label amendment-2). This file is not edited after the seal. Results go to results/amendment-2-run1/ and to FINDINGS.md. No earlier file, seal or output is changed: the protocol seal, AMENDMENT-1 and every first output stay as they are.

## Why

A 10-model review of the delivered package raised six fixes that need new runs or a recorded decision (private notes hold the review). This amendment answers them with one sealed run and two recorded decisions.

## What was seen before this seal

- Everything in results/exposure-ledger.md, plus every sealed output of extension-run1, the clean rerun and AMENDMENT-1. These include the 0.885 coverage on Post-3, which is why this audit exists.
- A timing probe on 2026-12-10, run to size this run, printed full-data counts for the family-blocked rules: 16 of 17 covered, mean width 0.1351, RMS ratio 0.713; and without the two judge-reranked sources, 15 of 17, mean width 0.0463, RMS ratio 0.721. It also reprinted the sealed primary (16 of 17, 0.144, 0.728) and the sealed rule without reranked sources (14 of 17, 0.0461, 0.737). The full-data family-blocked result A2(a) is therefore not prospective. The question split, the bootstrap and the audit were not computed before the seal.
- For the audit, I read `src/transfer_study.py`: `within_control` draws a simple random sample of n of the target's 1,000 labeled rows and passes every other row (about 3,310) as the unlabeled pool. I read the module docstring and the PPI++ helper in `src/ppi_core.py`, but not lines 100 to 167 (bins, merge, `stratppi`, `bayes_strat`). AMENDMENT-1.md describes the first implementation's merge rule in words. The second implementation was written from the StratPPI paper, section 4, before any comparison ran.

## Analyses

All on the 19 randomly labeled systems; endpoints on the 17 evaluation targets unless named. K = 5 throughout.

A1. Audit of within-system StratPPI at n = 300 (new code: `src/stratppi_indep.py`, which imports nothing from the first implementation).
- Replay: the sealed n = 300 draws for all 17 targets (5 seeds x 1,000, same generator calls as the sealed run). Each draw is scored by the first implementation and by the second on identical inputs. The first implementation's per-seed coverage must equal the sealed values exactly.
- New draws: 10,000 per system on all 19 systems, so the papers' two systems (RTR-10 and Post-6) act as positive controls. Each draw is scored three ways:
  - V1, the sealed design: truth is the mean of the 1,000 human labels, and the unlabeled pool is every other row. The StratPPI paper, section 5f, builds its unlabeled set the same way: the remaining labeled rows, with their labels hidden, joined to all unlabeled rows. V1 is scored by both implementations, plus the second implementation under proportional allocation (n_k from the population shares).
  - V2: the population is the 1,000 labeled rows. The unlabeled pool is the other 700 labeled rows, so the estimator's target and the truth are the same quantity. Both implementations score it.
- Per system: the gap between the mean NLI score over all 3,610 rows and over the 1,000 labeled rows, and its z value under random labeling. This uses no labels.
- Simultaneous intervals: Bonferroni Clopper-Pearson at family level 95% (each at 1 - 0.05/17 for the sealed 17 coverages, 1 - 0.05/19 for the 19 new-draw coverages). "Below nominal" means the upper bound is under 0.95.

A2. Family-blocked transfer. Families: Post (Post-1 to Post-8 and Post+auto_ais_reranking), RTR (the eight random-label RTR systems and RTR+auto_ais_reranking), and LLM-as-retriever alone.
- Sources for target t: every system outside t's family, so no Post-* source for a Post target and no RTR-* source for an RTR target, reranked variants included.
- Width: the same between-system t rule, calibrated on the 18 non-target systems, each estimated from the systems outside its own family, the target excluded. The target's labels are never used.
- A variant also drops both judge-reranked systems from sources and calibration.
- (a) on the full 1,000 labeled questions; (b) under the question split below.

A3. Question split. 500 random halves of the 1,000 labeled questions (seeds 0 to 499), both directions, 1,000 evaluations. Source corrections come from one half; the target's bin shares, score means and truth come from the other half. Bins stay on the target's 3,610 scores, which uses no labels. Rules: primary, without reranked sources, family-blocked, family-blocked without reranked. Reported: mean count covered of 17 and of 15, share of evaluations with 15 or more of 17, per-target coverage across evaluations, RMS ratio (median and central 95%) and mean width.

A4. Question-level cluster bootstrap. 10,000 resamples (seeds 0 to 9,999). Question IDs are resampled with replacement jointly for all 19 systems: the 1,000 labeled and the 2,610 unlabeled questions separately, so every resample has 1,000 labeled questions. Bins are rebuilt on each resample, and the whole zero-label pipeline is rerun for the primary, the rule without reranked sources and the family-blocked rule. Reported: percentile 95% intervals for the count covered of 17 and of 15, the RMS ratio over 17 and over 15, and mean width. This interval covers question sampling for these 19 fixed systems only. Over systems, the 17 targets remain a fixed cohort, so 16 of 17 and the ratio stay descriptive for this cohort.

A5. Pool dependence, recomputed from the sealed outputs: counts, widths and the RMS ratio on the 15 non-reranked targets for the primary and the rule without reranked sources, with the per-target unstratified errors written out.

Speed: A2 to A4 use a table form of the sealed estimator (`src/amend2_fast.py`). The run first checks it against the sealed outputs (all 19 targets, the K = 5 primary, the K = 5 rule without reranked sources, and K = 10) and against the sealed slow path on 3 resamples. It stops before any new analysis unless every value agrees within 1e-9 with no coverage flips.

## Decision rule for the audit (coded in `scripts/amendment2.py`, function `verdict`)

- `replay_failed`: the replay does not reproduce the sealed per-seed coverage.
- `bug_in_first_implementation`: more than 1% of replay draws on some target have bounds differing by more than 0.002, and on new draws Post-3 is below nominal under the first implementation but not under the second.
- Both implementations below nominal on Post-3 under V1:
  - `design_mismatch` when V2 is not below nominal for either implementation. The shortfall then comes from comparing against the 1,000-label mean while the unlabeled pool covers all 3,610 questions, the setup the paper also uses.
  - `estimator_failure_on_this_system` when V2 is also below nominal.
- `not_reproduced_on_new_draws`: neither implementation is below nominal on new draws.
- `implementations_disagree`: anything else.
- The positive controls are reported beside the verdict: RTR-10 and Post-6 should not be below nominal under V1.

## Recorded decisions (no run needed)

- H-goodhart is relabeled exploratory. The exposure ledger's second row records that AutoAIS minus human per system was computed for all 23 systems in the reading stage, with the two judge-reranked systems known as the two most inflated, before the hypothesis was written. GAP.md, Weakness 2 (file time 2026-12-09 01:13:53, before the seal at 01:24:28), states it too. The PROTOCOL.md sentence "ran before the seal on the two development systems only" is true of the baseline and the dev check. It is not true of everything seen before the seal.
- Allocation wording. The StratPPI real-data figure shows two StratPPI lines: Prop. (rho_k = w_k) and Heur. (rho_k proportional to w_k sigma_k, the Neyman-style one). Our baseline implements proportional allocation (BASELINE_FIDELITY.md, Methods). GAP.md line 8 calls the Figure 2 target "Neyman-style"; that is the wrong line of the figure for our comparison. The reproduction is partial: the ordering matched on both systems, but 2 of 8 pre-specified Table 2 widths fell within 0.003.

## Costs

CPU only, one process, under 1 GB of memory. Estimated 30 minutes: A1 new draws about 17, A4 about 9, A1 replay about 3, A3 about 1. Run through `prt heavy` because it exceeds 15 minutes.

## Failure handling

A crash keeps the partial directory, its log and its receipt. The next attempt uses a new run name (amendment-2-run2). Any code change goes in AMENDMENT-3.md with a new seal.

## Command

From the toolkit directory:
`PRT_HEAVY_GB=1 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment2.py <cache>/datasets/attributed-qa/ratings.csv amendment-2-run1`
The venv is built from the sealed environment/uv.lock (`uv sync --frozen -p 3.13`). The runner writes results/amendment-2-run1/, one gzip receipt and results/extension-run-amendment-2-run1.json. The first run's results/extension-run.json is not replaced.
