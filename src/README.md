# src

- `ppi_core.py`: the mean estimators (Clopper-Pearson and Wald classical intervals, the PPI difference estimate, PPI++ with lambda clipped to [0, 1], StratPPI with pool-share stratum weights and per-stratum clipped lambda (the control of record; the trials draw a simple random sample, so this is post-stratified sampling, erratum in AMENDMENT-3.md), the BayesPPI stratified difference estimate), NLI-score binning, and the zero-label transfer point and interval.
- `transfer_study.py`: leave-one-system-out transfer, the within-system control, the check-then-act rule and the paired bootstraps. Functions return plain dicts so the runners and tests share them.

`ppi_core.py` and `transfer_study.py` are covered by the protocol seal (`PROTOCOL.md`, `results/freeze.json`); editing them breaks the seal and the extension runner then refuses to start.

- `ppi_amend1.py`: AMENDMENT-1 estimator, `stratppi_nearest`, which merges a sparse stratum into its nearest kept stratum; identical to `ppi_core.stratppi` when no stratum is sparse. It is covered by its own seal, `results/amendment-1-freeze.json`.
- `amend2_fast.py`: table form of the sealed zero-label transfer for AMENDMENT-2. Per-bin sums let question resamples, question splits and family-blocked source rules run without rebuilding rows; the amendment run checks it against the sealed slow path first.
- `stratppi_indep.py`: the second within-system StratPPI, written from the StratPPI paper's section 4 without reading `ppi_core.py`, with lambda_k unclipped as Proposition 2 allows. The audit compares the two.

`amend2_fast.py` and `stratppi_indep.py` are covered by the AMENDMENT-2 seal, `results/amendment-2-freeze.json`.
- `stratppi_ladder.py`: StratPPI with the bin edges, stratum weights, lambda clipping and sparse-stratum merge as switches, so each convention of the two implementations can be toggled alone, plus a wrapper for GLIDE's StratifiedPPIMeanEstimator (the named reference). Its corners equal `ppi_core.py` and `stratppi_indep.py` to 1.2e-14. Covered by the AMENDMENT-3 seal, `results/amendment-3-freeze.json`.

Implementation reading note: the rectifier variance here uses the difference between the human-label gradient and the weighted autorater gradient, following Equation 11 and the appendix proof in the archived [StratPPI v2 paper](https://arxiv.org/abs/2406.04291v2). Algorithm 1, line 11 on page 6, prints a plus sign instead. The implementations in this package use subtraction. This discrepancy does not establish which expression the authors used in their experiments, and it does not change any saved result here.
