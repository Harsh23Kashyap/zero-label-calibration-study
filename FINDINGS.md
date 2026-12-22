# Findings

Question: can the AutoAIS judge-bias correction, learned from other systems' human labels, give a usable interval for a new system's human attribution rate with zero labels from that system, and when should a user fall back to labeling the system itself? Data: the released AttributedQA ratings.csv (Apache-2.0), 19 systems whose labeled questions are a random subset, sharing 1,000 human-labeled questions out of 3,610. Papers: StratPPI (Fisch et al., NeurIPS 2024, arXiv:2406.04291) and BayesPPI (same authors, arXiv:2405.06034). The protocol was locally hash-sealed on 2026-12-09 before the run (PROTOCOL.md). Each later amendment was locally hash-sealed before its run: AMENDMENT-2 (2026-12-10: StratPPI audit, family-blocked transfer, question split, question-level bootstrap), AMENDMENT-3 (2026-12-11: paired nested-population audit, factor ladder, question-level intervals, errata), AMENDMENT-4 (2026-12-12: Figure 2 Prop. rerun, budget-matched fallback, matched-truth coverage sweep, 1/n width test, errata) and AMENDMENT-5 (2026-12-12: the AMENDMENT-4 analyses rerun after a GLIDE exception stopped the first attempt). No earlier output was changed.

How to read the numbers: the 17 evaluation targets are a fixed cohort that share 1,000 questions and overlapping source pools. Counts such as 16 of 17 and the RMS ratio describe this cohort. The question-level cluster bootstrap gives their uncertainty from question sampling for these 19 systems only. No interval here generalizes over systems. Where no question-level interval exists, a range over targets is labeled descriptive. Intervals withdrawn in earlier rounds are listed under Withdrawn at the end.

## Primary result: zero-label transfer depends on the source pool

Actual local execution, reproduced by a clean rerun. The zero-label interval is a heuristic between-system prediction band: a t interval at the 95% level over the other systems' transfer errors (PROTOCOL.md), computed on one fixed cohort. No derivation gives it nominal 95% coverage; its realized coverage is what this section measures.

- With all 18 other systems as sources, the stratified band (K = 5 NLI-score bins) covered the 1,000-label human rate on 15 of the 15 targets that the judge did not rerank, at a mean width of 0.149.
- With the two judge-reranked systems removed from the sources, the same band covered 14 of those 15 targets (RTR-4 is missed), at a mean width of 0.046. Two sources set most of the width: removing them shrinks it by a factor of about 3 and costs one target. Coverage and width are read as a pair.
- Over all 17 targets the primary rule covered 16 of 17 at a mean width of 0.144. Its one miss is Post+auto_ais_reranking: 1,000-label rate 0.590, estimate 0.718, band 0.681 to 0.754. The rule without reranked sources covered 14 of 17 at 0.046; the sealed rule classifies that point count as inconclusive (the 14 of 17 band).
- The protocol's count threshold was 15 or more of 17, and the primary met it. A count of 17 cannot separate 0.95 coverage from 0.85 coverage (PROTOCOL.md, minimum detectable effect), so 16 of 17 is consistent with nominal coverage for this cohort and also with under-coverage; it does not show nominal coverage.
- Question-level cluster bootstrap (10,000 resamples; question IDs resampled jointly for all 19 systems, the 1,000 labeled and 2,610 unlabeled questions separately, bins rebuilt each time, the whole zero-label pipeline rerun): the primary covered 16 of 17 in 9,869 resamples and 15 of 17 in 131, and 15 of 15 non-reranked targets in all 10,000. Without reranked sources the percentile 95% interval for the count was 13 to 15 of 17 (full range 12 to 16; mean 14.2; 15 or more of 17 in 31.9% of resamples).
- RMS transfer error, stratified over unstratified, for all four source rules (cluster bootstrap 95% interval where one was run):

  | Source rule | over 17 | over 15 non-reranked | verdict over 15 |
  |---|---|---|---|
  | All 18 sources (primary) | 0.728 (0.688 to 0.786) | 0.696 (0.642 to 0.888) | below 1 in 99.9% of resamples |
  | No reranked sources | 0.737 (0.696 to 0.793) | 0.670 (0.603 to 1.007) | interval spans 1 |
  | Family-blocked | 0.713 (0.646 to 0.830) | 0.656 (0.527 to 1.121) | inconclusive (spans below 0.9 and above 1.1) |
  | Family-blocked, no reranked | 0.721 (no bootstrap) | 0.569 (no bootstrap) | point only |

  The per-bin correction had the lower RMS error over 17 targets under every rule. Over the 15 non-reranked targets only the primary rule's interval stays below 1. Under family-blocking the advantage of stratification is unresolved (0.527 to 1.121). The 15-target ratio removes the largest single error, +0.128 on Post+auto_ais_reranking. The per-target errors for each rule are in results/amendment-2-run1/summary.json (pool_dependence).

## Family-blocked transfer and question split

- Family-blocked sources (no Post-* source for a Post target, no RTR-* source for an RTR target, reranked variants included; width calibrated the same way on the 18 non-target systems): 16 of 17 covered, mean width 0.135; 15 of 15 non-reranked at 0.139. Without reranked sources: 15 of 17 at 0.046, missing both reranked systems; 15 of 15 non-reranked. These full-data counts are not prospective: a timing probe printed them before the AMENDMENT-2 seal (AMENDMENT-2.md).
- Cluster bootstrap of the family-blocked rule: 16 of 17 in 9,577 of 10,000 resamples and 15 of 17 in the rest; 15 of 15 non-reranked in 9,997 of 10,000.
- Question split (prospective; 500 random halves of the 1,000 labeled questions in both directions, 1,000 evaluations; source corrections from one half, the target's bin shares, score means and truth from the other): the primary covered a mean of 15.98 of 17, with 15 or more in all 1,000 evaluations and 15.00 of 15 non-reranked on average, mean width 0.155, median RMS ratio 0.746 (central 95% 0.695 to 0.808). Family-blocked: 15.98 of 17, 15 or more in all 1,000, 14.996 of 15, width 0.147, ratio 0.734 (0.682 to 0.796). The two rules without reranked sources reached 15 or more of 17 in 48.1% (14.48 of 17 on average, width 0.073) and 50.7% (14.48 of 17, width 0.072) of evaluations.

## Control beside it: within-system StratPPI

The control draws a simple random sample of n of the target's 1,000 labeled rows and weights the K = 5 strata, so it is post-stratified simple random sampling, not proportional allocation as PROTOCOL.md says (erratum in AMENDMENT-3.md). Two weighting conventions are reported. The first implementation (pool bin edges, pool-share weights, clipped lambda) is the sealed control of record: the control, fallback and labels-equivalent numbers below come from it. The paper corner (bin edges and weights from all rows the estimator sees, w_k = P(X in A_k) as in StratPPI section 4, lambda unclipped) is the convention the StratPPI paper specifies, named in AMENDMENT-4.md. The second implementation and GLIDE's StratifiedPPIMeanEstimator (glide-py 0.13.0, Apache-2.0, a third-party library that cites the StratPPI paper, not the authors' code) both implement the paper corner.

- At n = 300 target labels (1,000 trials in each of 5 resampling streams per target), the first implementation covered at a mean of 0.960 over the 17 targets, mean width 0.075. Simultaneous 95% Clopper-Pearson intervals (Bonferroni over 17) put two targets below nominal: Post-3, 4,426 of 5,000 (0.871 to 0.898), and Post-7, 4,517 of 5,000 (0.890 to 0.915).
- The paper corner on the same sealed draws (the AMENDMENT-3 factor ladder replay, summarized in results/paper-corner-headline.json): mean coverage 0.961, mean width 0.074, with the same two targets below nominal: Post-3, 4,518 of 5,000 (0.891 to 0.916), and Post-7, 4,586 of 5,000 (0.905 to 0.928).

Budget-matched comparison (AMENDMENT-4 P2, run as AMENDMENT-5; actual local execution, reproduced by a clean rerun). The check-then-act fallback (next section) spends 76.1 labels on average at m = 50 and 126.1 at m = 100. On the same replayed permutations (the replay equals the sealed check-then-act values exactly, maximum difference 0.0), within-system StratPPI spends 76 or 126 labels directly. Intervals on the paired difference cover trial randomness for these 17 systems only.

- m = 50 against 76 labels, first implementation: fallback mean coverage 0.9743 at mean width 0.1397, budget-matched StratPPI 0.9383 at 0.1491. Paired difference +0.0360 (0.0342 to 0.0378), width ratio 0.937. Verdict under the sealed rule: fallback_better. The paper corner gives 0.9745 against 0.9245, difference +0.0500 (0.0481 to 0.0519), ratio 0.961, the same verdict.
- The mean hides the worst target. The fallback's worst target is Post+auto_ais_reranking at 0.6348 (Clopper-Pearson 0.6213 to 0.6482); budget-matched StratPPI's worst is Post-7 at 0.9232 (0.9155 to 0.9304). A user who cares about the worst system would prefer the 76 labels spent directly.
- m = 100 against 126 labels, first implementation: 0.9889 against 0.9468, difference +0.0421 (0.0406 to 0.0436), widths 0.1393 against 0.1156 (ratio 1.205). Verdict: trade_off, more coverage at about 20% more width. The paper corner gives the same verdict (ratio 1.225). Worst targets: fallback Post+auto_ais_reranking 0.9076 (0.8992 to 0.9155), budget-matched Post-3 0.9184 (0.9105 to 0.9258).
- With each target's own rounded budget instead of the mean, budget-matched coverage is 0.9357 (m = 50) and 0.9461 (m = 100), first implementation.
- GLIDE skip counts: GLIDE skipped 1 budget-matched draw as sparse and failed on 1 (a ValueError) of 85,000 at m = 50, and none elsewhere in P2.

Matched-truth coverage against n (AMENDMENT-4 P3, all 19 systems, 2,000 trials per system and n, Clopper-Pearson). The population is each system's 1,000 labeled rows, so the truth is the estimand.

- The paper corner and GLIDE reach nominal coverage from n = 126 on, by all three sealed definitions: pooled 0.9516 (0.9494 to 0.9538), and every system's upper bound at least 0.95 from 126 on. Below that they are short: 0.9304 (0.9278 to 0.9329) at n = 76 and 0.9454 (0.9431 to 0.9477) at n = 100.
- The first implementation never meets the rule. It reaches 0.9540 at 126 and 0.9624 at 300, then falls to 0.9409 (0.9385 to 0.9433) at n = 500, where the unlabeled pool is only the other 500 rows. Its pool-share weights matter when the labeled fraction is large. At n = 25 it returned 5,168 non-finite intervals of 38,000, counted as misses (coverage 0.7547).
- GLIDE skip counts: at n = 25, 4,762 sparse skips and 492 failures of 38,000 draws (32,746 scored); at n = 50, 30 and 15; none from n = 76 on.
- The sampling fraction n / 1,000 grows along the grid, so coverage at large n includes a finite-population effect (paper corner 0.9948 at n = 500).

Labels-equivalent. n_eq = 300 x (control width / zero-label width)^2 is an extrapolated width-equivalent label count, not a coverage-equivalent one. Median 78.0 over the 17 targets (question-level 95% interval 54.7 to 99.7, control width held at its sealed mean), mean 95.7 (64.6 to 119.4). Post+auto_ais_reranking has the largest n_eq, 421.6, because its zero-label interval is the narrowest; it adds about 24.8 to the 17-target mean. The formula on the two mean widths (0.075 and 0.144) gives 81. AMENDMENT-4 P4 tested the 1/n scaling directly (9 values of n from 25 to 500, 1,000 trials each): median log-log slope -0.497 (range -0.505 to -0.479) for the first implementation and -0.492 for the paper corner, and the empirical width-equivalent median is 78.9 against 78.0 from the formula (paper corner 75.6 against 77.3). Verdict: scaling_holds for both.

- Within-system StratPPI at n = 50: mean coverage 0.9227 in the sealed run, counting 98 NaN trials as misses; the AMENDMENT-1 rerun with a nearest-stratum merge gives 0.9237 with no NaN trials (AMENDMENT-1.md). On the same 10,200 draws, clipped lambda gives 0.9239 and unclipped 0.8986 (results/amendment-1-clip-diagnostic.json), so clipping matters at n = 50.

## Check-then-act fallback

Draw m labels from the target, test whether the transferred correction fits them (|z| <= 1.96), and fall back to within-system StratPPI at n = 300 if it does not. 1,000 trials in each of 5 resampling streams per target, fixed in PROTOCOL.md. Rerunning these trials per question resample did not fit, so ranges over targets here are descriptive; the Monte Carlo intervals cover trial randomness for these 17 systems only.

- m = 50: mean coverage 0.974 over the 17 targets (Monte Carlo 0.9734 to 0.9752), mean labels 76.1, mean width 0.140. On Post+auto_ais_reranking the check accepted the zero-label interval in 1,734 of 5,000 trials (34.7%). An accepted trial reports that interval, which misses this system, so all 3,174 covered trials (0.635, Wilson 0.621 to 0.648) are fallbacks. The other reranked system was accepted in 89.0% of trials (descriptive), and its zero-label interval covers.
- m = 100: mean coverage 0.989 (Monte Carlo 0.9882 to 0.9896), mean labels 126.1. Post+auto_ais_reranking was accepted in 328 of 5,000 trials (6.6%), coverage 0.908 (Wilson 0.899 to 0.915). RTR+auto_ais_reranking was accepted in 78.9% of trials (descriptive).
- The budget-matched comparison above gives the label cost: at 76 labels the fallback has higher mean coverage and a narrower mean width, with a worst target of 0.635; at 126 labels it trades about 20% more width for higher mean coverage. These miss rates come from one judge-optimized system and do not generalize beyond it.

## Methods note: the Post-3 shortfall and the nested audit

This section explains why the within-system control under-covers Post-3 and Post-7 at 300 labels. It is a check on the control, not the study's lead.

- The control's unlabeled pool is every row outside the n drawn (pool construction from StratPPI section 5f) and its truth is the mean of the 1,000 labels (BayesPPI section 5.1.4). No StratPPI sentence we found defines coverage truth for AttributedQA, so this combination is called V1. Under V1 a second StratPPI implementation also under-covers Post-3: 9,054 of 10,000 new draws (simultaneous interval 0.896 to 0.914), against 8,873 of 10,000 (0.877 to 0.897) for the first. The second was written from the paper's section 4 by the same author, after the 0.885 Post-3 result was seen and after reading src/transfer_study.py, so it is a second implementation, not an independent one. With truth and estimand on the same rows (V2: population = the 1,000 labeled rows, unlabeled pool = the other 700), both cover: 0.964 (0.958 to 0.969) and 0.980 (0.976 to 0.984). V2 also shrinks the pool from 3,310 rows to 700, so this comparison changes two things at once.
- On Post-3 the mean NLI score over all 3,610 questions is 0.016 below the mean over the 1,000 labeled ones (z = -1.38 under random labeling, two-sided p about 0.17, an ordinary draw). Measured against the 1,000-label rate, the V1 estimate's mean error is -0.018 (first implementation) and -0.016 (second).
- On the papers' two benchmark systems, V1 coverage is 0.979 and 0.977 on RTR-10, and 0.941 (first) and 0.953 (second) on Post-6, where the first implementation is below nominal (upper bound 0.948). Over all 19 systems on new draws, V1 is below nominal for 4 systems under the first implementation (Post-3, Post-4, Post-6, Post-7) and for 2 under the second (Post-3, Post-7); under V2 no system is below nominal for either.

Paired nested-population audit (AMENDMENT-3 N1, actual local execution, reproduced by a clean rerun). Inside each system's 1,000 labeled rows, a random subset A plays the 1,000 labeled questions and the 1,000 rows play the population. Each interval is scored against the subset truth (the V1 analogue) and against the population truth with the same draws and pool, so only the truth changes. 200 subsets x 50 draws x 19 systems = 190,000 intervals per implementation and configuration; GLIDE skipped 0 of them as sparse in both configurations. Intervals are normal 95% over the 200 subsets and cover subset and draw randomness only.

- n = 83 (|A| = 277, V1's sampling fractions) is a low-label stress test, not the paper's n = 300 setup. Reference implementation: subset-truth coverage 0.9300 (0.9268 to 0.9332), population-truth coverage 0.9371 (0.9347 to 0.9395), paired difference -0.0071 (-0.0108 to -0.0034). The first implementation gives 0.9328, 0.9434 and -0.0107 (-0.0145 to -0.0068). Verdict under the sealed rule: shortfall_with_matched_truth for all three implementations. The P3 sweep agrees: the paper corner is short of nominal below 126 labels against the matched truth.
- n = 300 (|A| = 700), reference: 0.9773 (0.9756 to 0.9790) against 0.9793 (0.9782 to 0.9804), paired difference -0.0020 (-0.0040 to -0.0001). First implementation: 0.9501 against 0.9637, difference -0.0136 (-0.0167 to -0.0105). Verdict: truth_mismatch_lowers_coverage for all three. With the matched truth the interval covers at n = 300 in the audit, but there n labels 30% of the population, against 8.3% (300 of 3,610) in the real setup, so the audit's n = 300 row confounds n with the sampling fraction.
- By the subset's score-gap z (main configuration, reference, all systems; descriptive, no interval): subset-truth coverage is 0.796 when z <= -1.96 (100 system-subset pairs) and 0.785 when z > 1.96 (84 pairs), against 0.951 when |z| <= 1 (2,656 pairs). Population-truth coverage stays between 0.933 and 0.939 in every z bin. Post-3 subsets with z <= -1.38 give 0.846 (14 subsets), against 0.939 for the rest.

Implementation gap (AMENDMENT-3 N2, the sealed n = 300 draws replayed; every corner equals its implementation to 1.2e-14, and the replay equals the sealed control coverage on 17 of 17):

- Post-3 under V1: first 0.8852, second 0.9036, a gap of 0.0184 with 160 of 5,000 draws discordant. Switching only the stratum weights from pool shares to population shares moves coverage by +0.0200 (109% of the gap, 124 discordant draws). Switching only lambda clipping off moves it by -0.0002 (99 discordant draws that cancel). Switching only the bin edges moves it by +0.0060. Under V2 the weights switch carries 104% of the gap and clipping -0.0014.
- Over the 17 targets the weights switch is the largest single toggle under V2 on 17 of 17. Under V1 it is weights on 8, clipping on 8 and edges on 1, with a mean gap of only 0.0015.

Reading: neither the nested audit nor the factor ladder decomposes the Post-3 shortfall. They show three separate things: averaged over random subsets, the truth mismatch lowers coverage by 0.0020 at 300 labels for the reference implementation; a subset whose score mean sits far from the population's lowers it much more; and the gap between the two implementations comes from the stratum weighting convention. The Post-3 result is consistent with a mismatch between truth and estimand plus a labeled subset with a score gap of z = -1.38, reproduced by multiple implementations. We read it as a difference in evaluation setup; these experiments do not establish its cause on Post-3.

- The zero-label estimate weights bins by the target's 1,000 labeled questions and takes its within-bin score means from those same rows (PROTOCOL.md; src/ppi_core.py, transfer_point), so its target is the same question set as its truth, and the V1 mismatch does not apply to it.

## Judge-reranked systems (exploratory)

- H-goodhart is relabeled exploratory. Per-system AutoAIS minus human gaps for all systems were computed in the reading stage, with the two reranked systems known as the most inflated, before the hypothesis was written (results/exposure-ledger.md, row 2; GAP.md, Weakness 2).
- Descriptively, the two systems whose answers were reranked by AutoAIS have the two largest stratified errors of the 19 systems, signed or absolute: +0.128 (Post+auto_ais_reranking) and +0.046 (RTR+auto_ais_reranking). The next largest signed error is Post-8 at +0.007; the next largest absolute error is RTR-4 at -0.035.
- Unstratified with the reranked systems removed from the sources: 15 of 17, mean width 0.073.

## Other secondaries

- K = 10 strata: 16 of 17 covered, mean width 0.151, RMS ratio 0.766. Question-level cluster bootstrap (AMENDMENT-3 N3, 10,000 resamples): count 16 of 17 in the central 95% (16 to 16), RMS ratio 0.719 to 0.824 over 17 and 0.654 to 0.904 over 15, ratio below 1 in all resamples over 17.
- Naive intervals (source sampling variance only) are degenerate: stratified 3 of 17, unstratified 4 of 17, mean width about 0.010.
- Rank interval (maximum inner error): 16 of 17 for both, mean widths 0.247 and 0.310, above the 0.20 width that GAP.md set in advance as a failure of the idea. Erratum: PROTOCOL.md calls this interval distribution-free with coverage 18/19; that guarantee is withdrawn (AMENDMENT-3.md), because the inner errors come from 17-system fits while the target uses an 18-system fit and all systems share questions. Its coverage is descriptive only.

## Baseline reproduction (partial)

Actual local execution on the papers' two benchmark systems, RTR-10 (AQA1) and Post-6 (AQA2), 5 resampling streams x 1,000 trials at n = 300.

- The ordering classical > difference > stratified K = 5 from BayesPPI Table 2 holds on both systems in all 5 resampling streams.
- The reproduction is partial: 2 of 8 pre-specified Table 2 widths fall within the 0.003 tolerance. A post-hoc diagnosis suggests two explanations: the Table 2 "classical" values are close to Wald widths (0.1074 against 0.108, 0.1123 against 0.112) rather than Clopper-Pearson, and the PPI++ values are close to the binarized AutoAIS rater (0.0895 and 0.0883 against 0.089). Rounded values cannot establish either. The plain difference estimate (0.0892 against 0.099 on RTR-10, 0.0862 against 0.096 on Post-6) matches neither form and is not explained.
- Figure 2 Prop. (StratPPI, K = 10). The sampler trace in AMENDMENT-4.md shows the old baseline drew a simple random sample (scripts/baseline.py, `rng.choice(L, 300, replace=False)`), so its 0.0808 was post-stratified SRS; BASELINE_FIDELITY.md and AMENDMENT-2.md were wrong to call it proportional, and the AMENDMENT-3 erratum was right. AMENDMENT-4 P1 reran it with proportional allocation (5,000 trials): on RTR-10 the paper corner gives a mean width of 0.0785 (seed range 0.0784 to 0.0785) against about 0.078 read off Figure 2, verdict prop_within_tolerance, coverage 0.9714 (0.9664 to 0.9758). The first implementation gives 0.0800 under Prop. and 0.0808 under SRS (the old number reproduced); the paper corner under SRS gives 0.0788. GLIDE equals the paper corner on every P1 cell, with 0 skips and 0 failures. Post-6 Prop., paper corner: 0.0769, coverage 0.9488 (0.9423 to 0.9547). Wald 0.1074 and PPI++ 0.0849 from the earlier run stay within 0.006 of the plot.

## Validation and rerun

- Separately implemented local validation (validate/validate_extension.py, imports nothing from src/ or scripts/): 39 checks passed, 11 of 11 planted corruptions rejected, primary count recomputed as 16 of 17. It also passed on the attempt 3 rerun outputs (results/rerun3-extension-validation.json).
- Clean rerun of the first delivery (attempt 3, fresh venv from the lockfile): 6,169 leaf values compared across 9 output files, 0 differences (results/rerun.v1.json).
- The first validation of the AMENDMENT-1 outputs failed 1 of 24 checks (the validator left lambda unclipped); the fixed validator passes 24 of 24. The first validation of the AMENDMENT-2 outputs failed 2 of 59 checks through two validator defects; the fixed validator passes 59 of 59 on the run and its rerun, 13 of 13 corruptions rejected (results/validation-disposition.json).
- The first validation of the AMENDMENT-3 outputs failed 4 of 35 checks through a validator row-order defect. Version 2 passes 35 of 35 on the run and on the rerun, with 13 of 13 corruptions rejected (results/amendment-3-v2-validation.json, results/amendment-3-rerun1-validation.json). It reuses the seeds, row order and conventions named in AMENDMENT-3.md, so it is not fully independent.
- The first validation of the AMENDMENT-5 outputs failed 1 of 13 checks: the P4 fresh-width comparison on Post-3 at n = 78 exceeded the fixed 1.5% tolerance. After that failure, version 2 replaced the fixed width bounds with estimated 4.5-sigma bounds and increased the P4 fresh-draw sample from 200 to 1,000. The later pass uses a revised criterion; it does not establish that the initial difference came solely from Monte Carlo error or a validator defect. Version 2 (validate/validate_amendment5.py) passes 13 of 13 on the run and on the rerun, with 14 of 14 corruptions rejected (results/amendment-5-run1-v2-validation.json, results/amendment-5-rerun1-v2-validation.json). Its conventions and grids come from AMENDMENT-4.md, so it is not fully independent.
- Clean reruns in fresh venvs: AMENDMENT-1 and AMENDMENT-2, 6,434 values, 0 differences (results/rerun-amendment-2.json); AMENDMENT-3, 88,054 values, 0 differences (results/rerun-amendment-3.v2.json); AMENDMENT-5, 37,475 values, 0 differences (results/rerun-amendment-5.json). The combined record is results/rerun.json: 138,132 values, matched.
- The 9 arXiv citations from 2026 in GAP.md, IDEAS.md and SOURCES.md were checked against the arXiv API on 2026-12-11: all 9 IDs resolve, with titles and authors as cited (results/citation-check-2026.json).

## What failed

- Within-system StratPPI at n = 300 is below nominal on Post-3 and Post-7 under V1, under both conventions. The nested audit and the factor ladder describe contributing effects but do not decompose this shortfall.
- Against the matched truth, the paper corner is below nominal under 126 labels (0.9304 at 76), and the first implementation never meets the nominal rule on the grid (0.9409 at 500).
- At 76 labels the fallback's worst target covers 0.635, against 0.923 for StratPPI at the same budget.
- The sealed AMENDMENT-4 run stopped with exit 1 after 79.5 s when GLIDE raised a ValueError on one P2 draw; it is kept, and AMENDMENT-5 reran the same analyses with GLIDE failures counted.
- The n = 50 within-system control returned NaN in 98 of 85,000 trials, when a merged stratum had no labels; those count as misses. AMENDMENT-1 fixed the merge: 0 NaN trials, mean coverage 0.9237.
- The initial AMENDMENT-1, AMENDMENT-2 and AMENDMENT-3 validators failed checks after implementation differences or defects described above; corrected versions were rerun into new records. AMENDMENT-5 also changed its width-acceptance criterion after its initial failure. All original failure records remain preserved.
- Rerun attempts 1 and 2 of the first delivery did not finish (SIGTERM during setup, then a full disk on the last step). Attempt 3 is the record.
- 6 of 8 Table 2 widths are outside the pre-set tolerance, and the rank interval is wider than the pre-set 0.20 failure width.

## Limits

- 17 targets, one judge (T5-11B NLI), one dataset, and every system answers the same questions. The question split tests transfer to unseen questions inside this dataset; a different judge or dataset is not tested.
- The zero-label boundary: the target contributes no labels. Its NLI scores over all 3,610 rows set its bin edges, its 1,000 labeled questions set the bin shares and within-bin score means, and its 1,000 labels are used only as the truth. In the full-data runs the source corrections come from the same 1,000 questions; the question split removes that overlap. A variant with bin shares over all 3,610 rows was not run.
- The method transfers the per-bin mean residual, E[Y - f | bin], so it needs that residual to be about the same across systems. PROTOCOL.md's Hypothesis describes the mechanism as a shared P(Y | bin); AMENDMENT-4.md records the erratum.
- The between-system band assumes systems are exchangeable. A system tuned against the judge breaks that.
- The nested audit's and the P3 sweep's intervals cover subset and draw randomness for these 19 systems; they are not intervals over systems. Their population is each system's 1,000 labeled rows, not all 3,610. The pooled P3 interval understates uncertainty because systems share draws; the per-system intervals are the exact ones.
- GAP.md Weakness 3 (the Table 3 truth comes from the rows the trials resample) is retired by erratum in AMENDMENT-4.md as a weakness of practical size: the AMENDMENT-3 audit measured the truth-mismatch effect at -0.0020 at 300 labels. That is not the finite-population effect itself, which P3 shows grows with the sampling fraction.
- RTR-1, RTR-3, RTR-5 and RTR-7 are excluded because their labels are not a random subset.

## Unrun

- Zero-label transfer with bin shares over all 3,610 rows: proposed, no command yet.
- Check-then-act under the question-level bootstrap: not run (it reruns 85,000 trials per resample); its ranges over targets stay descriptive.
- A decomposition of the Post-3 shortfall into truth mismatch, subset score gap and weighting convention (for example a tau decomposition): proposed, no command yet.
- Checker miss rate per system, P(Y = 0 | AutoAIS = 1): proposed.
- Selectively labeled systems as a stress case: proposed.
- Bayesian stratified estimator against the authors' code: not possible, the "diem" package is not public.

## Withdrawn

- The first delivery's Wilson interval on 16 of 17 (0.73 to 0.99) and every bootstrap over targets treated dependent targets as independent; they are withdrawn as population intervals.
- The labels-equivalent range over targets (71 to 139), the check-then-act ranges (0.932 to 0.996 and 0.978 to 0.995) and the K = 10 range (0.56 to 0.86) are replaced by question-level or Monte Carlo intervals.
- "Proportional allocation" for the within-system control and for the old Figure 2 baseline point is withdrawn: both drew simple random samples (AMENDMENT-3 and AMENDMENT-4 errata).
- "Nominal 95%" for the zero-label interval is withdrawn: it is a heuristic between-system band.
- "Distribution-free, coverage 18/19" for the rank interval is withdrawn (AMENDMENT-3.md).
- "Within-system StratPPI at 76 and 126 labels was not run" is withdrawn: AMENDMENT-5 ran it.
- "Account for most of it" and "not a failure of StratPPI" for the Post-3 shortfall are withdrawn as unsupported by the analyses.
