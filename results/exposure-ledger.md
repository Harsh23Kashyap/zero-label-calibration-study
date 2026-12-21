# Exposure ledger

What was seen before the seal, so that the sealed analysis can be judged against it.

| date | what was computed | systems | could it steer the extension design |
|---|---|---|---|
| 2026-12-09 (reading stage) | label counts, which questions are labeled, mean NLI score on labeled vs unlabeled rows | all 23 | Yes. It led to excluding RTR-1, RTR-3, RTR-5, RTR-7. |
| 2026-12-09 (reading stage) | AutoAIS rate minus human rate on the 1,000 labeled rows, per system (range +15.0 to -5.5 points) | all 23 | Yes. Unstratified transfer error is close to a known function of these numbers, and the two judge-reranked systems were known outliers before the hypothesis was written. |
| 2026-12-09 | baseline widths and coverage (BASELINE_FIDELITY.md) | RTR-10, Post-6 | No. These are the development systems. |
| 2026-12-09 | AutoAIS equals nli_score > 0.5 | RTR-10, Post-6 | Mechanism statement only. |
| 2026-12-09 | dev check: zero-label transfer estimates and naive half-widths for the 2 development targets, using the other 18 systems' pooled labels | RTR-10, Post-6 as targets | Yes, for the design: naive half-widths (0.0051 to 0.0056) are smaller than the transfer errors (0.006 to 0.024), so the naive interval is kept only as a secondary. |

Not computed before the seal:
- any per-system stratified transfer error for the 17 evaluation systems
- any between-system or rank interval
- any check-then-act result
- any within-system control result for an evaluation system
