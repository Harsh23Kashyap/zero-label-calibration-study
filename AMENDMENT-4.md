# Amendment 4: Figure 2 Prop. rerun, budget-matched fallback, matched-truth coverage sweep, 1/n test, errata

Status: written on 2026-12-12 before the run and sealed with it (results/amendment-4-freeze.json, label amendment-4). This file is not edited after the seal. Results go to results/amendment-4-run1/. No earlier file, seal or output is changed.

## Why

A third 10-model review (private notes hold it) asked for five things before the study is sent:
- trace the baseline sampler, because BASELINE_FIDELITY.md and the AMENDMENT-3 erratum disagree on the allocation behind the Figure 2 "Prop." match;
- compare the check-then-act fallback with within-system StratPPI at the same label budget, on common draws;
- find the smallest n at which StratPPI reaches nominal coverage against a matched truth;
- name the weighting convention the StratPPI paper specifies and report the headline numbers under it;
- report GLIDE skip counts, and test the 1/n width scaling behind the labels-equivalent count with data on hand.

## Sampler trace (done before this seal, by reading code only)

- scripts/baseline.py, `one_trial`: `pick = rng.choice(L, N_LABELS, replace=False)` draws a simple random sample of 300 of the 1,000 labeled rows. `stratppi10` then calls `ppi_core.stratppi(y, fl, fu, K=10)`, which builds equal-frequency edges on the unlabeled pool and weights each stratum by its pool share N_k / N.
- So the 0.0808 RTR-10 width that BASELINE_FIDELITY.md compares with the Figure 2 "Prop." line (about 0.078) comes from post-stratified simple random sampling, not proportional allocation. BASELINE_FIDELITY.md (Ours, Target 3: "proportional allocation") and AMENDMENT-2.md (Recorded decisions: "Our baseline implements proportional allocation") are wrong on this point. The AMENDMENT-3 erratum is right.
- The Figure 2 Prop. match is therefore not established. P1 below reruns it with proportional allocation.

## Paper-faithful corner

The StratPPI paper (arXiv:2406.04291v2, section 4) defines the stratum weight as "wk = P(X ∈ Ak)", estimated "arbitrarily well using large amounts of unlabeled data". It defines strata on "the equal-mass quantiles" of the autorater score (section 5.2), and says mean estimation "is convex for any λ ∈ R", so lambda_k is not clipped. StratPPI Prop. sets the allocation "ρk = wk".

On the AMENDMENT-3 ladder this is the corner edges = population, weights = population ((n_k + N_k) / (n + N), the stratum's share of every row the estimator sees), clip = off. It is the second implementation's corner (merge = nearest, which does not fire at n = 300 in AMENDMENT-3). GLIDE's StratifiedPPIMeanEstimator implements the same convention without a merge rule. This amendment calls it the paper corner. The first implementation (pool edges, pool weights, clipped lambda) stays the sealed control of record, because the sealed control, fallback and n_eq numbers come from it. Every analysis below reports the first implementation, the paper corner and GLIDE side by side.

## What was seen before this seal

- Everything listed in AMENDMENT-3.md, plus every AMENDMENT-3 output, validation and rerun record and private/PANEL_FIXES_v3.md.
- Before writing this file, one grep of results/amendment-3-run1/*.json for skip keys: `glide_skipped_sparse` is 0 in all 40 places it appears in nested_audit.json. No other AMENDMENT-3 number was reopened.
- New code (scripts/amendment4.py, scripts/run_amendment4.py, tests/test_amendment4.py) was run on synthetic data only: tests (2 passed) and a timing probe of each job on synthetic data. No new analysis was run on the real ratings before this seal.

## Analyses

K = 5 unless named. "first", "paper" and "glide" are the three estimators above. A GLIDE draw with a stratum under 2 labeled or 2 pool rows is skipped and counted (`glide_skipped_sparse`). An interval with a non-finite bound counts as not covering and is counted (`nan_intervals`), as in the sealed control.

P1. Figure 2 Prop. rerun (RTR-10 and Post-6, K = 10, n = 300, 5 seeds x 1,000 trials, the sealed baseline's count).
- Strata: K = 10 equal-frequency edges on the system's nli_score over all 3,610 rows. w_k is each stratum's share of the 3,610 rows.
- Proportional allocation: n_k from w_k x 300 by largest remainder (`stratppi_indep.proportional_draw`), each drawn without replacement from the stratum's labeled rows. Pool: the other 3,310 rows. Truth: the mean of the 1,000 labels, as in the baseline.
- The same seeds also draw a simple random sample (the baseline's sampler) on a separate stream, so allocation and convention can be told apart.
- Generator: [2026, 12, 12, 1, seed, 0 for prop or 1 for SRS, sum of the system name's character codes].
- Decision rule (the baseline's sealed Target 3 tolerance): `prop_within_tolerance` if the paper-corner Prop. mean width on RTR-10 is within 0.006 of 0.078; otherwise `prop_outside_tolerance`. RTR-10 is the system the baseline compared with Figure 2. Post-6 and the other estimators are reported beside it.

P2. Budget-matched comparison on the sealed check-then-act draws (17 targets, m = 50 and m = 100, 5 seeds x 1,000 trials).
- Each trial replays the sealed generator call (`[seed, m, 11, sum of the target name's character codes]`) and permutation. The run stops unless the replayed first-implementation fallback equals the sealed per-seed accept rate, coverage, mean width and mean labels within 1e-12 on every target, m and seed.
- On the same permutation, within-system StratPPI uses the first n_b rows, with n_b = 76 for m = 50 and 126 for m = 100 (the sealed mean budgets 76.1 and 126.1, rounded down to whole labels), and also n_b = the target's own sealed mean labels, rounded. Pool: every other row of the 3,610.
- The fallback is scored by all three estimators (an accepted trial keeps the zero-label interval).
- Paired coverage difference D per trial = fallback covered minus budget-matched covered (n_b = 76 or 126). The mean of D over the 17 targets gets a normal 95% interval from the within-target trial variances. It covers trial randomness for these 17 systems only, not other systems.
- Also reported: mean widths and their ratio (fallback over budget-matched), discordant trials, worst-target coverage with a Clopper-Pearson interval, and GLIDE skips.
- Decision rule per m and estimator: `fallback_better` if the D interval lies wholly above 0 and the width ratio is at most 1; `budget_matched_stratppi_better` if the D interval lies wholly below 0 and the width ratio is at least 1; otherwise `trade_off`. The headline is the first implementation; the paper corner is reported beside it.

P3. Matched-truth coverage-vs-n sweep (all 19 randomly labeled systems).
- The population P is the system's 1,000 labeled rows, so the truth (the mean label over P) is the estimand. Labels: n rows of P drawn without replacement. Pool: the other 1,000 - n rows of P.
- Grid: n = 25, 50, 76, 100, 126, 150, 200, 300, 400, 500. 2,000 trials per system and n. Generator [2026, 12, 12, 3, n]. Row positions are the same for every system, because the systems share the labeled questions.
- Coverage per system gets a Clopper-Pearson 95% interval over its 2,000 trials. Pooled coverage over 19 x 2,000 intervals also gets one. Systems share draws and questions, so the pooled interval understates the uncertainty, and the per-system intervals are the exact ones.
- Reported per estimator: the smallest grid n from which the pooled Clopper-Pearson upper bound is at least 0.95 at that n and every larger n (headline: "reaches nominal coverage"); the same for the pooled point estimate; and the same with every system's upper bound at least 0.95. "Not reached" is a result.
- The sampling fraction n / 1,000 grows along the grid, so coverage at large n includes a finite-population effect. This is stated beside the result.

P4. 1/n width scaling on the sealed control design (17 targets, labels from the 1,000 labeled rows, pool = every other row).
- Grid: n = 25, 50, 78, 100, 150, 200, 300, 400, 500. 1,000 trials per target and n. Generator [2026, 12, 12, 4, n, sum of the target name's character codes]. Estimators: first and paper.
- Per target: the least-squares slope of log mean width on log n, where 1/n variance scaling predicts -0.5. The empirical labels-equivalent is the n at which the mean width equals the sealed zero-label width (log-log interpolation inside the grid, `None` outside). Also reported: the formula n_eq = 300 x (W300 / transfer width)^2 with this run's W300, and predicted over observed width at each n.
- Decision rule: `scaling_holds` if the median slope over the 17 targets lies in [-0.55, -0.45] and the median empirical n_eq is within 15% of the median formula n_eq; otherwise `scaling_departs`. A target outside the grid counts as infinite in the median.

## Errata to sealed files (recorded here; the sealed files stay unchanged)

- BASELINE_FIDELITY.md, Ours, Target 3, and AMENDMENT-2.md, Recorded decisions: "proportional allocation". The baseline's StratPPI K = 10 draw is post-stratified simple random sampling (see Sampler trace). P1 is the proportional-allocation rerun.
- PROTOCOL.md, Hypothesis: "if P(human says attributable | NLI score bin) is shared across systems". The method transfers the per-bin residual mean E[Y - f | bin], not P(Y | bin). The mechanism should read: if E[Y - f | NLI score bin] is shared across systems.
- GAP.md, Weakness 3 (the Table 3 truth comes from the same rows the trials resample) is retired as a weakness of practical size. In AMENDMENT-3 N1 at n = 300, changing the truth from the matched one to the subset one moved reference coverage by -0.0020 (-0.0040 to -0.0001). That is a truth-mismatch effect, not the finite-population inflation itself, and P3 reports coverage against the matched truth across n.

## Costs

CPU only, 6 worker processes, under 2 GB in total. A synthetic timing probe gives about 1,000 CPU seconds, so about 3 to 6 minutes of wall time.

## Failure handling

A crash keeps the partial directory, its log and its receipt. The next attempt uses a new run name (amendment-4-run2). Any code change goes in AMENDMENT-5.md with a new seal.

## Command

From the toolkit directory:
`PRT_HEAVY_GB=2 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment4.py <cache>/datasets/attributed-qa/ratings.csv amendment-4-run1`
The runner checks the protocol, amendment-2, amendment-3 and amendment-4 seals, refuses an existing run directory, writes one gzip receipt, and writes results/extension-run-amendment-4-run1.json. It does not replace results/extension-run.json.
