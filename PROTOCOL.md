# Protocol: leave-one-system-out transfer of the AutoAIS bias correction

## Status at registration

UNRUN; locally frozen on 2026-12-09 with `python3 -m prt seal`. The baseline (BASELINE_FIDELITY.md) and the development check ran before the seal on the two development systems only. results/exposure-ledger.md lists everything seen before the seal.

## Question

A new attributed-QA system is scored by the same autorater (T5-11B NLI, AutoAIS = score > 0.5) on the same questions as earlier systems. Can a per-score-bin judge-bias correction learned from the earlier systems' human labels give a valid 95% interval for the new system's human attribution rate with zero labels from the new system? If not, how many labels does a check that decides when to fall back cost?

## Hypothesis

Mechanism: if P(human says attributable | NLI score bin) is shared across systems, a system's overall judge bias comes mostly from where its scores fall. A per-bin correction then transfers, and a single-number correction does not. Systems whose answers were selected by AutoAIS break the per-bin calibration.

- H-transfer: the stratified zero-label between-system interval covers at least 15 of the 17 evaluation systems. The RMS error ratio, stratified over unstratified, has a paired bootstrap upper 95% bound below 1.
- H-goodhart: both judge-reranked systems (Post+auto_ais_reranking, RTR+auto_ais_reranking) have positive stratified transfer errors, and these are the two largest among the 19 systems.
- H-null: the ratio interval includes 1.
- H-fail: 13 or fewer of 17 covered.

## Data

- AttributedQA ratings.csv, sha256 fc534f1c..., from Attributed-QA commit 01f114b (Apache-2.0).
- 23 systems x 3,610 questions. Fields used: nli_score f, auto_ais, human_rating Y (Y = 1 for "Y", 0 for "N").
- RTR-1, RTR-3, RTR-5 and RTR-7 are excluded everywhere: their labels are not a random subset.
- The 19 remaining systems share one set of 1,000 labeled questions.

## Evaluation cohort

- Rule fixed now: the 19 randomly labeled systems minus the two development systems, giving 17 evaluation targets.
  - LLM-as-retriever
  - Post+auto_ais_reranking
  - Post-1, Post-2, Post-3, Post-4, Post-5, Post-7, Post-8
  - RTR+auto_ais_reranking
  - RTR-2, RTR-4, RTR-6, RTR-8, RTR-9, RTR-11, RTR-12
- Development slice used before the seal: RTR-10 and Post-6, the papers' AQA1 and AQA2.
  - They are used as baseline systems and as dev-check targets.
  - In the extension they appear only as sources. They also appear in the 19-system ranking for H-goodhart, but are not counted in any coverage endpoint.
- Estimand per target t: theta_t = mean human label over its 1,000 labeled questions. This is the same truth definition as BayesPPI section 5.1.4.

## Methods

All code is in `src/ppi_core.py`, `src/transfer_study.py` and `scripts/extension.py`. Run it through `scripts/run_extension.py`.

Zero-label transfer for target t, with sources S_t = the other 18 randomly labeled systems:

- Strata: K = 5 equal-frequency bins on the target's own nli_score over all 3,610 rows. No labels are used to build them.
- Stratified estimate: sum over k of w_tk (mean f_t in bin k + Delta_k).
  - w_tk is the share of the target's 1,000 labeled questions in bin k.
  - Delta_k is the mean of (Y - f) over every source labeled row in bin k.
- Unstratified estimate: mean f_t + mean(Y - f) pooled over source labeled rows.
- Intervals:
  1. Naive: source sampling variance only.
  2. Between-system t: estimate plus or minus t(0.975, S) x RMS of the inner errors. The inner errors are leave-one-out transfer errors computed among the 18 sources only (target untouched), and S = 18.
  3. Rank: plus or minus the maximum absolute inner error. Distribution-free under exchangeable systems, coverage 18/19 = 0.947.

Check-then-act (m = 50, and m = 100 as secondary), 1,000 trials x 5 seeds per target:
- Draw m of the target's labeled rows.
- Compute residuals r = Y - g on those rows, where g = f + Delta for the row's bin. Compute z = mean(r) / (sd(r) / sqrt(m)).
- If |z| <= 1.96, report the between-system t interval.
- Otherwise fall back to within-system StratPPI at n = 300: the same m rows plus 300 - m more, K = 5, proportional allocation, tuned lambda_k, and the unlabeled pool = the other 3,310 rows.

## Control

Strongest equally informed control for the zero-label question:
- unstratified transfer with the same sources and the same between-system interval
- the label-using reference, within-system StratPPI (K = 5, tuned) at n = 300 and n = 50, with 1,000 trials x 5 seeds per target

The reference's coverage is inflated by the finite-population truth (BayesPPI Table 3 effect). The transfer estimators do not resample target labels, so they get no such inflation.

## Primary endpoint

Number of the 17 evaluation systems whose 95% stratified between-system t interval contains theta_t, with a Wilson 95% interval.

Numerical target:
- 15 or more of 17 supports H-transfer.
- 14 is inconclusive.
- 13 or fewer is H-fail.

## Analysis plan

- Independent unit: the system. There are 17 evaluation targets. Sources overlap between targets, and all systems answer the same questions, so targets are not independent. The bootstrap over targets treats them as if they were, and is reported as approximate.
- Clustering: questions are shared across systems. This is not modeled beyond the system-level bootstrap.
- Minimum detectable effect (dev check, Wilson at n = 17):
  - 15 of 17 gives an interval of 0.66 to 0.97.
  - 12 of 17 gives 0.47 to 0.87.
  - So the count separates nominal coverage from coverage near 0.70. It cannot separate 0.95 from 0.85.
  - The RMS ratio carries the finer comparison.
- Discordant-pair floor for the stratified versus unstratified coverage comparison: at least 3 discordant systems before any statement that one covers more systems. With fewer, report "no difference resolvable".
- Equivalence margin for a tie on the RMS ratio: 0.9 to 1.1.
- Methods:
  - Wilson interval for counts.
  - Paired bootstrap over targets (10,000 resamples, seeds 0 to 4, each reported) for the RMS ratio and for mean check-then-act coverage.
  - Per-target Wilson interval for check-then-act coverage over 5,000 trials.
- Labels saved: n_eq = 300 x (control width at n = 300 / transfer interval width)^2 per target. This uses the 1/n scaling of StratPPI variance and is approximate. Report the mean with a bootstrap interval.
- Inconclusive: 14 of 17, or the ratio interval spans both below 0.9 and above 1.1.

## Secondary measures

- Coverage and width of the naive and rank intervals, and of the unstratified versions.
- Sources excluding the two judge-reranked systems. This is a rule a practitioner can apply from how systems were built.
- K = 10 strata.
- Signed stratified and unstratified errors for all 19 systems (H-goodhart).
- Check-then-act at m = 50 and m = 100: mean coverage, worst-target coverage with Wilson interval, accept rate per target, mean labels and mean width.
- Control coverage and width at n = 50 and n = 300.

## Costs

- CPU only. Estimated under 15 minutes on one core. No downloads.
- One run produces about 5 MB in results/.

## Rerun tolerance

- The zero-label results are deterministic: a clean rerun must reproduce every zero-label number exactly.
- Trial-based numbers use fixed seeds and must also match exactly on the same lockfile.
- On a different platform, mean widths and coverage may differ by at most 0.002 and 0.5 points.

## Failure handling

- A crash or a broken seal stops the run. The partial directory and its receipt are kept, a new run directory is used, and any code change goes in AMENDMENT-1.md with a new seal.
- If a source bin has no labeled rows, its correction is set to 0. With 18 sources of 1,000 labels each this is not expected for K = 5 or K = 10; any occurrence is reported.
- Results are never overwritten.

## Validation scope

- A separate validator must recompute, from `zero_label_per_target.json` and ratings.csv without importing producer modules:
  - the primary count
  - two targets' stratified estimates
  - one target's check-then-act accept rate from raw draws
- The baseline estimators are cross-checked against ppi_py (difference and PPI++ widths within 0.00016).
- Not validated: Bayesian stratified against the authors' unreleased code.

## Unrun

- The extension itself: `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_extension.py <workspace>/cache/datasets/attributed-qa/ratings.csv extension-run1`
- Checker miss rate per system, P(Y = 0 | AutoAIS = 1). Proposed and not part of this seal.
- Selectively labeled systems as a stress case. Proposed.
- Clean rerun and independent validation (later stages).
