# Baseline fidelity

Written on 2026-12-09 before any baseline trial was run. The Verdict section was added after the run.

## Reported

Target 1. BayesPPI (arXiv:2405.06034v1), Table 2. Mean 95% interval width at n = 300 human labels, averaged over 1,000 trials:

| method | AQA1 (RTR-10) | AQA2 (Post-6) |
|---|---|---|
| classical (Clopper-Pearson) | 0.108 | 0.112 |
| difference estimate (PPI of Angelopoulos et al. 2023) | 0.099 | 0.096 |
| stratified K = 5 (Bayesian, equal-frequency bins) | 0.084 | 0.080 |
| difference + ptune (PPI++) | 0.089 | 0.089 |

Target 2. BayesPPI Table 3, coverage at n = 300 over 1,000 trials:

| method | AQA1 | AQA2 |
|---|---|---|
| classical | 97.8 | 97.3 |
| difference estimate | 98.8 | 99.0 |
| stratified K = 5 | 97.3 | 97.0 |

Target 3 (approximate). StratPPI (arXiv:2406.04291v2) Figure 2, AttributedQA panel, read off the plot at n = 300: classical about 0.108, PPI++ about 0.085, StratPPI with proportional allocation (K = 10) about 0.078.

Ordering claimed by both papers on both systems: classical wider than the difference estimate, which is wider than the stratified estimate.

## Ours

- Data: the released ratings.csv (sha256 fc534f1c...), 3,610 rows per system. The two systems are RTR-10 and Post-6, named in BayesPPI footnotes 4 and 5.
- Trial: sample n = 300 of the system's 1,000 labeled rows without replacement. The unlabeled pool is all other 3,310 rows, labels hidden, following BayesPPI section 5.1.3 ("use all the remaining autorater labels"). The papers say "3000 autorater labels"; the release has 3,610 per system, so our N is 3,310 rather than about 2,700 to 3,000. A larger N slightly narrows the PPI intervals.
- Truth for coverage: the mean of all 1,000 human labels of that system, as in BayesPPI section 5.1.4.
- Autorater score f: nli_score (T5-11B NLI probability).
- Classical: Clopper-Pearson at alpha 0.05. Wald is reported alongside.
- Difference estimate: PPI mean interval with lambda = 1, normal approximation.
- Stratified K = 5: my reimplementation of the BayesPPI stratified difference estimate. K equal-frequency bins on the unlabeled scores. A bin with fewer than 3 labeled or 3 unlabeled members joins a miscellaneous bin. Bin weights are Dirichlet(counts + 1/K). Bin means are Gaussian, with Student t below 30 labeled members. The interval is the 2.5 and 97.5 percentiles of 10,000 Monte Carlo draws. The authors' "diem" package is not public, so this is the main source of possible mismatch. The analytic Gaussian version is reported as a check.
- PPI++: lambda power-tuned and clipped to [0, 1], as in ppi_py. Cross-checked against ppi_py.ppi_mean_ci on a sample of trials.
- StratPPI (Target 3): K = 10 equal-frequency strata, proportional allocation, per-stratum tuned lambda_k.
- Seeds: 5 seeds of 1,000 trials each, so 5,000 trials per system. The paper used 1,000. Per-seed means are reported to show spread.

## Tolerance

Fixed before running:

- Widths in Targets 1 and 2: within plus or minus 0.003 of each reported value. This allows for rounding to three decimals and for the 3,310 versus about 3,000 unlabeled pool.
- The Monte Carlo standard error of a 1,000-trial mean width is about 0.0001. A miss larger than 0.003 is therefore a real difference and gets a written reason.
- Coverage: within plus or minus 1.5 points of each Table 3 value. With 1,000 trials at 97% coverage the binomial standard error is about 0.5 points, so 1.5 points is three standard errors.
- Target 3 (read off a plot): within plus or minus 0.006.
- Ordering: classical > difference > stratified K = 5 on both systems, in every seed. This is a hard requirement.
- If a width misses the tolerance and the ordering holds, the baseline counts as "ordering reproduced, level differs by X". It does not count as an exact reproduction.

## Verdict

Run 2026-12-09, actual local execution: `results/baseline-dev-run1/` (5 seeds x 1,000 trials per system, 111.9 s including the ppi_py cross-check, log in `results/baseline-dev-run1.log`). Per-seed spread of every mean width was at most 0.0003.

The ordering is reproduced and the levels are partly reproduced. Under the definitions fixed above, 2 of the 8 Table 2 widths fall inside plus or minus 0.003.

| method (pre-specified) | RTR-10 ours / paper | Post-6 ours / paper | within 0.003 |
|---|---|---|---|
| classical, Clopper-Pearson | 0.1103 / 0.108 | 0.1152 / 0.112 | yes / no (+0.0032) |
| difference estimate, NLI score | 0.0892 / 0.099 | 0.0862 / 0.096 | no / no (-0.010) |
| Bayesian stratified K = 5 | 0.0835 / 0.084 | 0.0848 / 0.080 | yes / no (+0.0048) |
| PPI++, NLI score | 0.0849 / 0.089 | 0.0828 / 0.089 | no / no |

- Ordering classical > difference > stratified K = 5 holds on both systems in all 5 seeds. On Post-6 the margin between the difference estimate and Bayesian stratified is small (0.0862 against 0.0848, with no overlap between seed ranges).
- Coverage, Table 3 targets (tolerance 1.5 points):
  - classical: 98.2 against 97.8 and 98.3 against 97.3 (both in)
  - difference: 98.2 against 98.8 (in) and 97.0 against 99.0 (out)
  - stratified K = 5: 97.9 against 97.3 and 95.9 against 97.0 (both in)
- StratPPI Figure 2, read off the plot (tolerance 0.006): Wald 0.1074 against about 0.108, PPI++ 0.0849 against about 0.085, StratPPI K = 10 0.0808 against about 0.078. All three are in.

Post-hoc diagnosis (authored diagnostic, written after the misses were seen; `results/baseline-diag-run1/`, 2 seeds x 1,000 trials):
- Wald matches Table 2 "classical" on both systems: 0.1074 against 0.108 and 0.1123 against 0.112. That suggests the table used Wald widths, even though section 2 says Clopper-Pearson.
- AutoAIS equals nli_score > 0.5 on every row of both systems. PPI++ on the binary AutoAIS decision gives 0.0895 and 0.0883, against Table 2's 0.089 and 0.089. That suggests the BayesPPI difference rows used the binarized rater, while StratPPI Figure 2's PPI++ (about 0.085) matches the continuous score (0.0849).
- The plain difference estimate fits neither form: 0.0892 continuous and 0.1033 binary against 0.099 on RTR-10; 0.0862 and 0.1008 against 0.096 on Post-6.
- Limiting the unlabeled pool to the 2,610 never-labeled rows widens the intervals by at most 0.0015, so pool size does not explain the misses.

Decision: the baseline is "ordering reproduced, level differs". The extension depends only on the estimators as implemented here, and they agree with ppi_py to within 0.00016 in width over 50 trials per system. So the extension goes ahead, and every comparison it makes uses our own within-system control rather than the paper's numbers. The four unexplained misses (difference on both systems, stratified and Clopper-Pearson on Post-6) are open questions for the authors.
