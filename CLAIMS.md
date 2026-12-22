# Claims

Every sentence and number that may appear on the site or in the email. Each claim lists its evidence label and the files or JSON pointers that hold its numbers. claims.json was rebuilt on 2026-12-12 by private/scratch/writer-final/build_claims_v4.py, which resolves every pointer; display values are the numbers in each sentence.

Counts over the 17 targets describe this fixed cohort (shared questions, overlapping source pools). Their uncertainty comes from the question-level cluster bootstrap, and no interval here generalizes over systems. A range over targets with no question-level interval is labeled descriptive.

Control of record: the first implementation (pool edges, pool-share weights, clipped lambda) supplies the sealed control, fallback and labels-equivalent numbers. The paper corner (population edges and weights, w_k = P(X in A_k), lambda unclipped; AMENDMENT-4.md) is the convention the StratPPI paper specifies; the second implementation and GLIDE implement it. C36, C40 and C43 report the headline numbers at the paper corner.

Proposed email lead (the handoff stage decides): the reproduction in one clause with its limit (C36, with C22 for the partial Table 2 match), then the source-pool transfer result (C1 and C34: 15 of 15 at width 0.149 with all sources, 14 of 15 at 0.046 without the two judge-reranked sources), then one question. C37 and C38 (budget-matched fallback and its worst target) are the runner-up. The Post-3 audit (C10, C11, C28, C29) is a methods note and does not lead.


## C1

On the 15 targets that the judge did not rerank, the zero-label stratified band, built from all 18 other systems as sources, covered the 1,000-label human rate for 15 of 15 at a mean width of 0.149.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/family_blocked/primary/non_reranked_15`; `results/amendment-2-run1/summary.json#/family_blocked/no_reranked/non_reranked_15`; `results/rerun-amendment-2.json#/matched`

## C2

Over all 17 targets the primary rule covered 16 of 17 at a mean width of 0.144, and the rule without reranked sources covered 14 of 17 at 0.046, a point count the sealed rule classifies as inconclusive.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/family_blocked/primary/evaluation_17`; `results/amendment-2-run1/summary.json#/family_blocked/no_reranked/evaluation_17`; `PROTOCOL.md`; `results/rerun.v1.json#/matched`

## C3

The 17 targets are a fixed cohort that share 1,000 questions, and a count of 17 cannot separate 0.95 coverage from 0.85, so 16 of 17 is consistent with nominal coverage and also with under-coverage; it does not show nominal coverage.

- Label: authored diagnostic
- Evidence: `PROTOCOL.md`; `results/amendment-2-run1/summary.json#/family_blocked/primary/evaluation_17/strat_covered`

## C4

In a question-level cluster bootstrap with 10,000 resamples, the primary rule covered 16 of 17 targets in 9,869 resamples and 15 of 17 in 131, and all 15 non-reranked targets in every resample.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/cluster_bootstrap/primary/count17_distribution`; `results/amendment-2-run1/summary.json#/cluster_bootstrap/primary/share_count15_eq15`; `results/rerun-amendment-2.json#/matched`

## C5

Over 17 targets the per-bin correction had a lower RMS transfer error than a single-number correction under all four source rules (ratios 0.728, 0.737, 0.713 and 0.721); over the 15 non-reranked targets only the primary rule's cluster bootstrap interval stays below 1 (0.696, 0.642 to 0.888), while the rule without reranked sources spans 1 (0.603 to 1.007) and the family-blocked rule is inconclusive (0.527 to 1.121).

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/family_blocked/primary`; `results/amendment-2-run1/summary.json#/family_blocked/no_reranked`; `results/amendment-2-run1/summary.json#/family_blocked/family_blocked`; `results/amendment-2-run1/summary.json#/family_blocked/family_blocked_no_reranked`; `results/amendment-2-run1/summary.json#/cluster_bootstrap/primary/ratio15_percentile95`; `results/amendment-2-run1/summary.json#/cluster_bootstrap/no_reranked/ratio15_percentile95`; `results/amendment-2-run1/summary.json#/cluster_bootstrap/family_blocked/ratio15_percentile95`; `PROTOCOL.md`; `results/rerun-amendment-2.json#/matched`

## C6

The first delivery's Wilson interval on 16 of 17 (0.73 to 0.99) and its bootstrap intervals over targets treated dependent targets as independent, so they are withdrawn as population intervals; ranges over targets with no question-level interval are labeled descriptive.

- Label: actual local execution
- Evidence: `results/extension-run1/summary.json#/primary_all_sources_K5/strat_between_t`; `results/extension-run1/summary.json#/primary_all_sources_K5/rms_ratio_strat_over_unstrat`; `AMENDMENT-3.md`; `results/rerun.v1.json#/matched`

## C7

With family-blocked sources (no Post-* source for a Post target, no RTR-* source for an RTR target), the interval covered 16 of 17 targets at a mean width of 0.135 and 15 of 15 non-reranked targets; these full-data counts were printed by a timing probe before the amendment was sealed, so they are not prospective.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/family_blocked/family_blocked/evaluation_17`; `results/amendment-2-run1/summary.json#/family_blocked/family_blocked/non_reranked_15`; `AMENDMENT-2.md`; `results/rerun-amendment-2.json#/matched`

## C8

Across 1,000 question-split evaluations, with source corrections from one half of the labeled questions and the truth from the other half, the primary rule covered 15 or more of 17 targets in all 1,000, a mean of 15.98, at a mean width of 0.155.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/question_split/primary`; `results/rerun-amendment-2.json#/matched`

## C9

Within-system StratPPI with 300 target labels, drawn as a simple random sample and post-stratified, covered at a mean of 0.960 over the 17 targets at a mean width of 0.075, and simultaneous 95% intervals put two targets below nominal: Post-3 at 4,426 of 5,000 (0.871 to 0.898) and Post-7 at 4,517 of 5,000 (0.890 to 0.915).

- Label: actual local execution
- Evidence: `results/extension-run1/summary.json#/control/300`; `results/amendment-2-run1/stratppi_audit.json#/simultaneous_95/sealed_n300_17_targets/Post-3`; `results/amendment-2-run1/stratppi_audit.json#/simultaneous_95/sealed_n300_17_targets/Post-7`; `AMENDMENT-3.md`; `results/rerun.v1.json#/matched`

## C10

When the truth is the mean of the 1,000 labels and the unlabeled pool is every other row (StratPPI's pool with BayesPPI's truth), a second StratPPI implementation by the same author also under-covered Post-3: 9,054 of 10,000 new draws (simultaneous 95% interval 0.896 to 0.914), against 8,873 of 10,000 (0.877 to 0.897) for the first.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/audit_post3/new_draws/v1_indep`; `results/amendment-2-run1/summary.json#/audit_post3/new_draws/v1_prod`; `results/amendment-2-run1/summary.json#/audit_post3/simultaneous`; `AMENDMENT-3.md`; `results/rerun-amendment-2.json#/matched`

## C11

When the truth is the mean over the same rows the estimator targets, both implementations cover Post-3, at 0.964 (0.958 to 0.969) and 0.980 (0.976 to 0.984); this is consistent with a mismatch between truth and estimand, reproduced by multiple implementations, though this comparison also shrinks the unlabeled pool from 3,310 rows to 700.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/audit_post3/new_draws/v2_prod`; `results/amendment-2-run1/summary.json#/audit_post3/new_draws/v2_indep`; `results/amendment-2-run1/summary.json#/audit_post3/simultaneous/v2_prod`; `results/amendment-2-run1/summary.json#/audit_post3/simultaneous/v2_indep`; `AMENDMENT-3.md`; `results/rerun-amendment-2.json#/matched`

## C12

On Post-3 the mean judge score over all 3,610 questions is 0.016 below the mean over its 1,000 labeled questions (z = -1.38 under random labeling, an ordinary draw), and measured against the 1,000-label rate the estimate's mean error is -0.018 and -0.016 in the two implementations.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/audit_post3/selection`; `results/amendment-2-run1/summary.json#/audit_post3/new_draws/v1_prod/bias`; `results/amendment-2-run1/summary.json#/audit_post3/new_draws/v1_indep/bias`; `results/rerun-amendment-2.json#/matched`

## C13

With that truth and pool, on new draws over all 19 systems, the first implementation is below nominal for 4 systems (Post-3, Post-4, Post-6, Post-7) and the second for 2 (Post-3, Post-7); when truth and estimand match neither is below nominal for any system.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/stratppi_audit.json#/simultaneous_95/new_draws_19_systems`; `results/amendment-2-run1/summary.json#/audit_verdict`; `results/rerun-amendment-2.json#/matched`

## C14

On the papers' two benchmark systems the same setup gives coverage 0.979 and 0.977 on RTR-10 and 0.941 and 0.953 on Post-6 for the first and second implementation; the first on Post-6 is below nominal (upper bound 0.948).

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/audit_paper_systems/RTR-10/new_draws`; `results/amendment-2-run1/summary.json#/audit_paper_systems/Post-6/new_draws`; `results/amendment-2-run1/stratppi_audit.json#/simultaneous_95/new_draws_19_systems/Post-6/v1_prod`; `results/rerun-amendment-2.json#/matched`

## C15

On the replayed Post-3 draws the two implementations differ on 160 of 5,000 draws (0.8852 against 0.9036); switching only the stratum weights from pool shares to population shares moves coverage by +0.0200, 109% of the gap, while switching only lambda clipping moves it by -0.0002.

- Label: actual local execution
- Evidence: `results/amendment-3-run1/summary.json#/ladder_post3/V1/coverage`; `results/amendment-3-run1/summary.json#/ladder_post3/V1/discordant_first_vs_second`; `results/amendment-3-run1/summary.json#/ladder_post3/V1/single_toggles_from_first`; `results/rerun-amendment-3.v2.json#/matched`

## C16

As an extrapolated width-equivalent label count, the zero-label band is as wide as within-system StratPPI with a median of 78.0 labels over the 17 targets (question-level 95% interval 54.7 to 99.7); Post+auto_ais_reranking has the largest count, 421.6, and adds about 24.8 to the mean of 95.7.

- Label: actual local execution
- Evidence: `results/amendment-3-run1/summary.json#/bootstrap/labels_equivalent`; `results/extension-run1/summary.json#/labels_equivalent_stratppi`; `results/amendment-5-run1/summary.json#/p4_width_scaling`; `results/rerun-amendment-3.v2.json#/matched`

## C17

A 50-label check accepted the zero-label interval for Post+auto_ais_reranking in 1,734 of 5,000 trials (34.7%), and that interval misses this system, so coverage was 0.635 (Wilson 0.621 to 0.648); this miss rate comes from one judge-optimized system.

- Label: actual local execution
- Evidence: `results/extension-run1/summary.json#/check_then_act/50/accept_rate/Post+auto_ais_reranking`; `results/extension-run1/summary.json#/check_then_act/50/min_coverage`; `results/rerun.v1.json#/matched`

## C18

With a 50-label check and fallback to 300 labels, mean coverage was 0.974 over the 17 targets (Monte Carlo 0.9734 to 0.9752, trial randomness only) at 76.1 labels on average.

- Label: actual local execution
- Evidence: `results/extension-run1/summary.json#/check_then_act/50/mean_coverage`; `results/extension-run1/summary.json#/check_then_act/50/mean_labels`; `results/amendment-3-run1/summary.json#/check_then_act_monte_carlo/50`; `results/rerun.v1.json#/matched`

## C19

A 100-label check accepted the wrong interval for Post+auto_ais_reranking in 6.6% of trials, coverage 0.908 (Wilson 0.899 to 0.915), with mean coverage 0.989 over the 17 targets at 126.1 labels on average.

- Label: actual local execution
- Evidence: `results/extension-run1/summary.json#/check_then_act/100`; `results/rerun.v1.json#/matched`

## C20

Descriptively, the two judge-reranked systems have the two largest stratified errors of the 19 systems, +0.128 and +0.046; this comparison is exploratory because the per-system judge gaps were seen before the protocol was sealed.

- Label: actual local execution
- Evidence: `results/extension-run1/summary.json#/primary_all_sources_K5/signed_error_all19`; `results/exposure-ledger.md`; `AMENDMENT-2.md`; `results/rerun.v1.json#/matched`

## C21

The rank interval covered 16 of 17 at mean widths of 0.247 (stratified) and 0.310 (unstratified), above the 0.20 width set in advance as a failure; the 18/19 distribution-free guarantee in the protocol is withdrawn by erratum, so this coverage is descriptive.

- Label: actual local execution
- Evidence: `results/extension-run1/summary.json#/primary_all_sources_K5/strat_rank_max`; `results/extension-run1/summary.json#/primary_all_sources_K5/unstrat_rank_max`; `GAP.md`; `AMENDMENT-3.md`; `results/rerun.v1.json#/matched`

## C22

The baseline reproduced the BayesPPI Table 2 width ordering (classical, then difference, then stratified) on both of the paper's systems in all 5 resampling streams, but only 2 of 8 Table 2 widths fall within 0.003, so the reproduction is partial.

- Label: actual local execution
- Evidence: `BASELINE_FIDELITY.md`; `results/baseline-dev-run1/summary.json`; `results/rerun.v1.json#/compared/4`

## C23

A post-hoc diagnosis suggests that two Table 2 classical widths are Wald intervals (0.1074 against 0.108, 0.1123 against 0.112) rather than the Clopper-Pearson intervals the text names; rounded values cannot establish it.

- Label: authored diagnostic
- Evidence: `BASELINE_FIDELITY.md`; `results/baseline-dev-run1/summary.json`

## C24

A second implementation in validate/ recomputed the primary count as 16 of 17 and passed 39 checks with 11 of 11 planted corruptions rejected; for the second amendment it passed 59 of 59 checks, for the third 35 of 35 and for the fifth 13 of 13, with 13, 13 and 14 corruptions rejected. The initial second-, third- and fifth-amendment reports failed 2, 4 and 1 checks, respectively. The fifth-amendment pass followed revised width tolerances and more fresh draws, so it uses a changed criterion; the initial discrepancy is not established as a validator defect. One of its 14 rejected mutations stopped the validator with an exception. The earlier failure records remain available.

- Label: separately implemented local validation
- Evidence: `results/extension-validation.json#/checks`; `results/extension-validation.json#/corruption_tests`; `results/amendment-2-v2-validation.json`; `results/amendment-3-v2-validation.json#/checks_passed`; `results/amendment-3-v2-validation.json#/corruptions_rejected`; `results/amendment-3-validation.json`; `results/amendment-5-run1-v2-validation.json#/checks_passed`; `results/amendment-5-run1-v2-validation.json#/corruptions_rejected`; `results/amendment-5-validation.json#/checks_passed`; `results/validation-disposition.json`

## C25

Clean reruns in fresh environments matched the first delivery on 6,169 values, the first two amendments on 6,434 values, the third on 88,054 values and the fifth on 37,475 values, with 0 differences.

- Label: clean rerun
- Evidence: `results/rerun.v1.json#/leaf_values_compared`; `results/rerun-amendment-2.json#/leaf_values_compared`; `results/rerun-amendment-3.v2.json#/leaf_values_compared`; `results/rerun-amendment-5.json#/leaf_values_compared`; `results/rerun.json#/matched`

## C26

Within-system StratPPI at 50 labels returned NaN in 98 of 85,000 trials; with a nearest-stratum merge it covered 0.9237, and on the same 10,200 fresh draws a clipped lambda covered 0.9239 against 0.8986 unclipped, as in GLIDE.

- Label: actual local execution
- Evidence: `AMENDMENT-1.md`; `results/diag-control50-run1/control50_nan.json`; `results/amendment-1-run1`; `results/amendment-1-clip-diagnostic.json`

## C27

The data are 19 systems answering the same 3,610 questions, 1,000 of which carry human labels drawn at random.

- Label: actual local execution
- Evidence: `PROTOCOL.md`; `results/extension-run1/summary.json#/pool`

## C28

In a low-label stress test inside each system's 1,000 labeled rows at the real setup's sampling fractions (277-row subsets, 83 labels, 200 subsets x 50 draws, 19 systems), the reference implementation covered the subset truth at 0.9300 (0.9268 to 0.9332) and the population truth at 0.9371 (0.9347 to 0.9395), a paired difference of -0.0071 (-0.0108 to -0.0034), so at 83 labels coverage is short even when truth and estimand match.

- Label: actual local execution
- Evidence: `results/amendment-3-run1/summary.json#/nested_pooled/matched_fractions/reference_glide`; `results/amendment-3-run1/summary.json#/nested_verdict/matched_fractions`; `results/rerun-amendment-3.v2.json#/matched`

## C29

At 300 labels in the same audit the reference implementation covered the subset truth at 0.9773 and the population truth at 0.9793, a paired difference of -0.0020 (-0.0040 to -0.0001); the first implementation gave 0.9501 against 0.9637, a difference of -0.0136 (-0.0167 to -0.0105).

- Label: actual local execution
- Evidence: `results/amendment-3-run1/summary.json#/nested_pooled/n300/reference_glide`; `results/amendment-3-run1/summary.json#/nested_pooled/n300/first`; `results/amendment-3-run1/summary.json#/nested_verdict/n300`; `results/rerun-amendment-3.v2.json#/matched`

## C30

Coverage against the subset truth fell to 0.796 when the subset's score gap was z <= -1.96 (100 system-subset pairs) and 0.785 when z > 1.96 (84 pairs), against 0.951 when |z| <= 1, while coverage against the population truth stayed between 0.933 and 0.939 in every bin.

- Label: actual local execution
- Evidence: `results/amendment-3-run1/nested_audit.json#/matched_fractions/implementations/reference_glide/by_gap_z_all_systems`; `results/rerun-amendment-3.v2.json#/matched`

## C31

Over the 17 targets the stratum weights switch carried the implementation gap under the matched design on 17 of 17, while under the mismatched design weights led on 8, clipping on 8 and edges on 1, with a mean gap of only 0.0015.

- Label: actual local execution
- Evidence: `results/amendment-3-run1/factor_ladder.json#/targets`; `results/amendment-3-v2-validation.json#/checks`; `results/rerun-amendment-3.v2.json#/matched`

## C32

With K = 10 strata the primary rule covered 16 of 17 at a mean width of 0.151, and the question-level cluster bootstrap kept the count at 16 of 17 in its central 95% with an RMS ratio of 0.766 (0.719 to 0.824).

- Label: actual local execution
- Evidence: `results/amendment-3-run1/summary.json#/bootstrap/k10_primary`; `results/extension-run1/summary.json#/all_sources_K10`; `results/rerun-amendment-3.v2.json#/matched`

## C33

All 9 arXiv papers from 2026 cited in the novelty search resolve on the arXiv API with the titles and authors cited.

- Label: authored diagnostic
- Evidence: `results/citation-check-2026.json#/all_found`; `GAP.md`; `IDEAS.md`

## C34

With the two judge-reranked systems removed from the sources, the band covered 14 of the same 15 targets at a mean width of 0.046, so two sources set most of the 0.149 width and their removal costs one target.

- Label: actual local execution
- Evidence: `results/amendment-2-run1/summary.json#/family_blocked/no_reranked/non_reranked_15`; `results/amendment-2-run1/summary.json#/family_blocked/primary/non_reranked_15`; `results/rerun-amendment-2.json#/matched`

## C35

The zero-label interval is a heuristic between-system prediction band on a fixed cohort, a t interval at the 95% level over the other systems' errors, not a nominal 95% interval.

- Label: authored diagnostic
- Evidence: `PROTOCOL.md`; `results/amendment-2-run1/summary.json#/family_blocked/primary/evaluation_17`

## C36

Rerun with proportional allocation at the paper's weighting convention, the StratPPI K = 10 width on RTR-10 at 300 labels is 0.0785 against about 0.078 in StratPPI Figure 2 (coverage 0.9714, 0.9664 to 0.9758); the older 0.0808 came from a simple random sample.

- Label: actual local execution
- Evidence: `results/amendment-5-run1/summary.json#/p1_prop_rerun/RTR-10/prop/paper`; `results/amendment-5-run1/summary.json#/p1_prop_rerun/RTR-10/srs/first`; `results/amendment-5-run1/summary.json#/p1_prop_rerun/verdict`; `AMENDMENT-4.md`; `results/rerun-amendment-5.json#/matched`

## C37

At the same 76 labels on common draws, the 50-label check-then-act fallback covered 0.9743 at width 0.1397 against 0.9383 at width 0.1491 for within-system StratPPI, a paired difference of +0.0360 (0.0342 to 0.0378, trial randomness for these 17 systems).

- Label: actual local execution
- Evidence: `results/amendment-5-run1/summary.json#/p2_budget_matched/50/first`; `results/amendment-5-run1/summary.json#/p2_replay_max_abs_diff`; `results/rerun-amendment-5.json#/matched`

## C38

The fallback's worst target at that budget covered 0.6348 (Post+auto_ais_reranking, 0.6213 to 0.6482), against 0.9232 (0.9155 to 0.9304) for budget-matched StratPPI's worst target, Post-7.

- Label: actual local execution
- Evidence: `results/amendment-5-run1/summary.json#/p2_budget_matched/50/first/worst_fallback`; `results/amendment-5-run1/summary.json#/p2_budget_matched/50/first/worst_budget_mean`; `results/rerun-amendment-5.json#/matched`

## C39

At 126 labels the 100-label fallback covered 0.9889 against 0.9468 for StratPPI, a difference of +0.0421 (0.0406 to 0.0436), but at 1.205 times the width, a trade-off.

- Label: actual local execution
- Evidence: `results/amendment-5-run1/summary.json#/p2_budget_matched/100/first`; `results/rerun-amendment-5.json#/matched`

## C40

Against the matched truth, StratPPI at the paper's weighting convention reaches nominal coverage from 126 labels on (0.9516, 0.9494 to 0.9538, all 19 systems), and covers 0.9304 at 76 and 0.9454 at 100.

- Label: actual local execution
- Evidence: `results/amendment-5-run1/summary.json#/p3_coverage_sweep/paper`; `results/rerun-amendment-5.json#/matched`

## C41

The first implementation, our control of record, never meets that rule on the grid: it covers 0.9540 at 126 labels but 0.9409 (0.9385 to 0.9433) at 500, where the unlabeled pool is only 500 rows.

- Label: actual local execution
- Evidence: `results/amendment-5-run1/summary.json#/p3_coverage_sweep/first/pooled_by_n/126`; `results/amendment-5-run1/summary.json#/p3_coverage_sweep/first/pooled_by_n/500`; `results/amendment-5-run1/summary.json#/p3_coverage_sweep/first/smallest_n_pooled_upper_ge_095`; `results/rerun-amendment-5.json#/matched`

## C42

Width scales as 1/sqrt(n): the median log-log slope over the 17 targets is -0.497, and the empirical width-equivalent median is 78.9 labels against 78.0 from the formula.

- Label: actual local execution
- Evidence: `results/amendment-5-run1/summary.json#/p4_width_scaling/first`; `results/rerun-amendment-5.json#/matched`

## C43

At the paper's weighting convention the 300-label control covers a mean of 0.961 at width 0.074 over the 17 targets on the sealed draws, with Post-3 at 4,518 of 5,000 and Post-7 at 4,586 of 5,000 still below nominal, and the fallback at 50 labels covers 0.9745.

- Label: actual local execution
- Evidence: `results/paper-corner-headline.json#/design/V1/summary/second_impl`; `results/paper-corner-headline.json#/design/V1/per_target/Post-3/second_impl`; `results/paper-corner-headline.json#/design/V1/per_target/Post-7/second_impl`; `results/amendment-5-run1/summary.json#/p2_budget_matched/50/paper/mean_coverage_fallback`; `AMENDMENT-4.md`

## C44

GLIDE skipped 0 of 190,000 nested-audit intervals per configuration as sparse; in the coverage sweep it skipped 4,762 and failed on 492 of 38,000 draws at 25 labels, 30 and 15 at 50, and none from 76 on.

- Label: actual local execution
- Evidence: `results/amendment-3-run1/nested_audit.json#/matched_fractions/glide_skipped_sparse`; `results/amendment-3-run1/nested_audit.json#/n300/glide_skipped_sparse`; `results/amendment-5-run1/summary.json#/p3_coverage_sweep/glide/pooled_by_n/25`; `results/amendment-5-run1/summary.json#/p3_coverage_sweep/glide/pooled_by_n/50`; `results/rerun-amendment-5.json#/matched`

## Withdrawn or restated

- The first delivery's Wilson interval (0.73 to 0.99) and every bootstrap over targets are withdrawn as population intervals (C6). The labels-equivalent range (71 to 139), the check-then-act ranges (0.932 to 0.996 and 0.978 to 0.995) and the K = 10 range (0.56 to 0.86) are replaced by question-level or Monte Carlo intervals (C16, C18, C32).
- "Nominal 95% zero-label interval" is restated as a heuristic between-system prediction band (C35, C1).
- Old C1 is split: the 15 of 15 result with all sources (C1) and the 14 of 15 result without reranked sources (C34).
- "16 of 17 is consistent with nominal coverage" now also says it is consistent with under-coverage (C3).
- "The protocol's inconclusive band" is restated as the sealed rule's classification of the point count (C2).
- "Labels-equivalent" is restated as an extrapolated width-equivalent label count, now tested directly (C16, C42); "Post+auto_ais_reranking alone contributes 421.6" is restated as that target's count, which adds about 24.8 to the mean (C16).
- "Within-system StratPPI at the same label count was not run" is withdrawn: AMENDMENT-5 ran it (C37, C38, C39).
- "Two classical widths match Wald" is restated as a diagnosis that suggests it (C23).
- "At the paper's label fractions" for the 83-label audit is restated as a low-label stress test (C28).
- "Account for most of it" and "not a failure of StratPPI" for the Post-3 shortfall are withdrawn as unsupported; FINDINGS.md says the analyses do not decompose it.
- "Proportional allocation" for the control (C9) and for the old Figure 2 baseline point (C36) is restated as post-stratified simple random sampling.
- "Design mismatch, not a bug in our code" is restated as "consistent with a mismatch, reproduced by multiple implementations" (C11), with the paired nested audit beside it (C28, C29).
- "Atypical labeled subset" is restated: z = -1.38 is an ordinary draw (C12).
- "Positive controls" for RTR-10 and Post-6 is restated as the papers' benchmark systems (C14).
- "The paper's design" is restated as StratPPI's pool with BayesPPI's truth (C10).
- "Biased by" is restated as the mean error against the 1,000-label rate (C12).
- "Written from the paper without reading the first" is restated as a second implementation by the same author (C10).
- The labels-equivalent headline is the median, 78.0, not the mean, 95.7 (C16).
- "Distribution-free, coverage 18/19" for the rank interval is withdrawn (C21).
- "H-goodhart is supported" is restated as exploratory and descriptive (C20).
- "true human attribution rate" is restated as the 1,000-label human rate (C1).
