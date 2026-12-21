# Substance

## What an expert learns

On AttributedQA, StratPPI's per-bin judge correction transferred from other systems covers 15 of 15 non-reranked targets with zero target labels at a mean width of 0.149 when all 18 systems are sources, but only 14 of 15 at 0.046 once the two judge-reranked systems are dropped, so two sources set most of the width; and spending the 76 labels of a 50-label check-then-act directly on within-system StratPPI gives lower mean coverage (0.9383 against 0.9743, paired difference +0.0360, 0.0342 to 0.0378) but a much better worst target (0.9232 against 0.6348).

## Strongest objection

The zero-label band is a heuristic between-system prediction band on one fixed cohort of 17 targets that share 1,000 questions, one judge and one dataset, not a nominal 95% interval. A count of 17 cannot separate 0.95 coverage from 0.85, so 16 of 17 is consistent with under-coverage too. Under family-blocked sources the stratification advantage over the 15 non-reranked targets is unresolved (RMS ratio 0.527 to 1.121), and the rule without reranked sources gives 14 of 17, which the sealed rule classifies as inconclusive. The budget-matched intervals cover trial randomness for these 17 systems only, and the fallback's worst case comes from one judge-optimized system. The within-system control of record is the first implementation, not the paper's weighting convention; at the paper corner the control and the fallback give the same verdicts (C43, C37 beside its paper-corner value 0.9745), but the first implementation never reaches nominal coverage against the matched truth on the n grid (0.9409 at 500 labels), while the paper corner does from 126 labels. The Post-3 shortfall at 300 labels is not decomposed; the nested audit and the factor ladder describe contributing effects only, and the 83-label audit is a low-label stress test.

## Auditor verdict

Accept (auditor, final round, 2026-12-12). The source-pool result and the budget-matched comparison are measured, sealed, validated by a second implementation and reproduced by a clean rerun, and the objection above is stated in the package rather than left for the reader. All 44 claims trace to evidence and appear on the site (AUDIT.md).
