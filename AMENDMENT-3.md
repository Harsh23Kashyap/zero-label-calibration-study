# Amendment 3: paired nested-population audit, factor ladder, question-level intervals, errata

Status: written on 2026-12-11 before the run and sealed with it (results/amendment-3-freeze.json, label amendment-3). This file is not edited after the seal. Results go to results/amendment-3-run1/. No earlier file, seal or output is changed.

## Why

A second 10-model review (private notes hold it) found that the AMENDMENT-2 audit verdict is not isolated. V2 changed two things at once: it matched the truth to the estimand, and it shrank the unlabeled pool from 3,310 rows to 700. The three StratPPI implementations also disagree on Post-3 under V1 (0.8873, 0.9054, 0.9094), with no factor isolated and no reference named. Three secondary ranges were still bootstrap over targets, which C6 withdrew. This amendment answers those points with one sealed run and records the errata below.

## What was seen before this seal

- Everything in results/exposure-ledger.md, AMENDMENT-1 and AMENDMENT-2, and every output of their runs, reruns and validators. That includes the AMENDMENT-2 audit numbers: Post-3 under V1 at 0.8873 (first implementation) and 0.9054 (second) on 10,000 new draws, under V2 at 0.964 and 0.980; on the replayed sealed draws 0.8852 and 0.9036; 61.3% of replayed bounds differing by more than 0.002, and 160 of 5,000 replayed draws where coverage flips between implementations; the validator's third implementation at 0.9094 and 0.9786; and on n = 50 draws, clipped lambda 0.9239 against unclipped 0.8986.
- New code was checked on synthetic data (a timing probe and tests/test_amendment3.py, 3 passed). One smoke run of the worker on the real ratings checked the code path before the seal: 3 subsets x 2 draws, 12 resamples and the full ladder, with the seal check bypassed and stdout sent to /dev/null. It exited 0. Its output (private/scratch/a3-smoke/) was not opened, so no nested-audit, ladder or new bootstrap number was seen before this seal. The ladder part of that smoke run computed the same draws this run replays, so its file is a duplicate and is not a result.

## Reference implementation

GLIDE's `StratifiedPPIMeanEstimator` (glide-py 0.13.0 from the sealed lockfile, Apache-2.0, github.com/EmertonData/glide) is the named reference. It cites the StratPPI paper, weights strata by population shares (labeled plus unlabeled), and leaves lambda_k unclipped. It takes strata from the caller and has no merge rule. Here its strata are equal-frequency bins on every row the estimator sees (labeled plus pool), so it matches the second implementation's conventions. Correction: GLIDE is a third-party library. It is not the paper authors' own code, which the docstring of validate/glide_crosscheck_a1.py and the AMENDMENT-2 validation notes claim.

## Analyses

All on the 19 randomly labeled systems; K = 5 unless named.

N1. Paired nested-population audit inside the 1,000 labeled rows (primary for this amendment).
- Population P is a system's 1,000 labeled rows, so its truth is known on every row. A subset A of P plays the role of the 1,000 labeled questions in V1. Labels are drawn from A, and the unlabeled pool is every row of P not drawn, so the estimator targets the mean over P.
- Each interval is scored twice, against the subset truth (the mean label over A, the V1 analogue) and against the population truth (the mean label over P). The draws, the pool and the interval stay the same, and only the truth changes. That makes it the one-factor paired test.
- Main configuration ("matched_fractions"): |A| = 277 and n = 83. These keep V1's two fractions, |A| / |P| = 1,000 / 3,610 and n / |A| = 300 / 1,000. Secondary ("n300"): |A| = 700 and n = 300.
- 200 subsets x 50 draws per configuration. The subsets and draws use the same question indices for every system (generator [2026, 12, 11, |A|, s]), as the real 1,000 labeled questions are shared.
- Scored by the first implementation, the second, and the reference. GLIDE skips a draw with a sparse stratum, and the run counts those skips.
- Intervals: the mean over subsets of per-subset coverage, with a normal 95% interval over the 200 subsets. This interval covers subset and draw randomness for these fixed systems and labels. It is not an interval over systems.
- Also reported: per-system results, coverage by the subset's score-gap z (the same statistic as AMENDMENT-2's selection z), and Post-3 coverage on subsets with z <= -1.38 (its realized V1 value) against the rest. These are descriptive.

Decision rule (`nested_verdict` in scripts/amendment3.py), per implementation on the pooled 19-system result. The headline is the reference in the main configuration.
- `shortfall_with_matched_truth`: the population-truth coverage interval lies wholly below 0.95.
- `truth_mismatch_lowers_coverage`: otherwise, and the paired difference (subset minus population) has its interval wholly below 0.
- `no_resolvable_truth_effect`: otherwise, and the paired difference interval contains 0.
- `other`: the paired difference interval lies wholly above 0.

N2. Factor ladder on the replayed sealed n = 300 draws (all 17 targets, Post-3 named).
- These are the same generator calls as the sealed control. Every draw is scored under V1 (pool = the other 3,310 rows) and V2 (pool = the other 700 labeled rows), with identical picks.
- `src/stratppi_ladder.py` turns each convention that separates the two implementations into a switch: edges (pool or population), weights (pool shares or population shares), lambda clipping (on or off), and the merge rule (it follows the edges switch; at n = 300 a merge is not expected, and the run counts any).
- All 8 combinations are scored, plus both implementations and GLIDE with each edge rule. The run stops unless the first corner equals the first implementation and the second corner equals the second implementation within 1e-12 on every draw, and unless the first implementation's coverage equals the sealed control coverage on all 17 targets.
- Reported per target and design: coverage, width and bias under each setting; the gap (second corner minus first); each single toggle from the first corner with its share of the gap and its discordant draws; main effects over the 8 settings; and the largest single toggle. "Isolated" means that one toggle alone carries at least 75% of the gap.

N3. Question-level cluster bootstrap for two ranges that were bootstrap over targets. The 10,000 resamples are AMENDMENT-2's (seeds [b, 2026, 12, 4]), with bins rebuilt on each.
- K = 10, primary rule: percentile 95% intervals for the count covered of 17 and of 15, the RMS ratio over 17 and over 15, and the mean width.
- Labels-equivalent: n_eq,t = 300 x (control width / transfer width)^2. The transfer width is recomputed on each resample. The control width is held at its sealed n = 300 Monte Carlo mean, because rerunning 5,000 StratPPI trials per resample does not fit. The median over the 17 targets is the headline (sealed point 78.0), and the mean is reported beside it.
- The run first checks the unresampled K = 10 estimates and widths against the sealed run (1e-9) and the 17 sealed n_eq values (1e-6). It stops if either fails.

N4. Check-then-act mean coverage (m = 50, m = 100). Rerunning the trials per question resample is not cheap, so this range stays descriptive. The run adds a Monte Carlo interval from the sealed per-target coverages over 5,000 trials. That interval covers trial randomness for these 17 systems only.

## Errata to sealed files (recorded here; the sealed files stay unchanged)

- PROTOCOL.md, Methods and Check-then-act: "proportional allocation". The control and the fallback draw a simple random sample of n of the target's 1,000 labeled rows, then weight strata by the unlabeled pool's shares. They are post-stratified simple random sampling, not proportional allocation. AMENDMENT-2's V1-prop line is the only proportional-allocation draw in the study.
- PROTOCOL.md, Methods, interval 3: "Distribution-free under exchangeable systems, coverage 18/19 = 0.947". This guarantee is withdrawn. Inner errors come from 17-source fits and the target's error from an 18-source fit, and all systems share questions. The rank interval's coverage is therefore descriptive only.
- PROTOCOL.md, Analysis plan: "Report the mean with a bootstrap interval" (labels saved). The headline is the median, because one target (Post+auto_ais_reranking, 421.6) drives the mean. The bootstrap over targets is replaced by N3.
- PROTOCOL.md, Analysis plan: the paired bootstrap over targets, used for the RMS ratio and for mean check-then-act coverage, treats targets as independent. AMENDMENT-2 A4 and N3 replace it where they can. Elsewhere such ranges are labeled descriptive.
- AMENDMENT-2.md, What was seen: "The second implementation was written from the StratPPI paper, section 4, before any comparison ran." That is true of the code, but its author had already seen the 0.885 Post-3 result and had read src/transfer_study.py. It is a second implementation by the same author, not an independent one.
- AMENDMENT-2.md, A1: "the StratPPI paper, section 5f, builds its unlabeled set the same way". The pool construction comes from StratPPI. The truth definition (the mean of the 1,000 labels) comes from BayesPPI section 5.1.4. No StratPPI sentence quoted here defines coverage truth for AttributedQA, so "the paper's design" means this combination.
- AMENDMENT-2.md, decision rule: "positive controls" for RTR-10 and Post-6. They are the papers' benchmark systems. The first implementation's V1 coverage on Post-6 has an upper bound below nominal, so they do not serve as positive controls.

## Costs

CPU only, 6 worker processes, under 2 GB in total. Estimated 10 to 20 minutes: N1 about 6, N2 about 3, N3 about 8.

## Failure handling

A crash keeps the partial directory, its log and its receipt. The next attempt uses a new run name (amendment-3-run2). Any code change goes in AMENDMENT-4.md with a new seal.

## Command

From the toolkit directory:
`PRT_HEAVY_GB=2 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment3.py <cache>/datasets/attributed-qa/ratings.csv amendment-3-run1`
The runner checks the protocol, amendment-2 and amendment-3 seals, refuses an existing run directory, writes one gzip receipt, and writes results/extension-run-amendment-3-run1.json. It does not replace results/extension-run.json.
