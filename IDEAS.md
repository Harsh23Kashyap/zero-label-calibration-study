# Ideas

## Candidates

1. **Leave-one-system-out transfer of the stratified judge-bias correction (chosen).**
   - Learn the per-stratum AutoAIS rectifier from the other 18 randomly labeled systems and apply it to a held-out system that has zero labels.
   - Build the interval from the spread of transfer errors across systems, a between-system random effect.
   - Compare stratified with unstratified transfer, and both with within-system StratPPI at n = 300.
   - Add a 50-label check that decides whether to accept the transferred estimate or fall back to within-system labels.
   - Tests whether the judge's miscalibration is shared across systems once score strata are fixed.
2. **Goodhart stress test.** Measure how far a correction learned on ordinary systems misses on the two systems whose answers were reranked by AutoAIS. Folded into candidate 1 as a pre-named secondary analysis.
3. **Coverage with an honest truth.** Re-measure BayesPPI Table 3 coverage after removing the finite-population effect (truth = mean of the 1,000 labels while trials resample them), using a split where the truth rows are disjoint from the trial rows. A useful correction, but small.
4. **Selective labeling stress case.** Run StratPPI on RTR-1, RTR-3, RTR-5 and RTR-7, whose labels are not random (RTR-1 labeled rows average NLI 0.418 against 0.141 unlabeled), and measure the bias a user would get. There is no ground truth for those systems, so it can only show disagreement, not error.
5. **Checker miss rate.** Estimate P(human says not attributable | AutoAIS says attributable) with StratPPI-style rectification, as the "how often did my checker miss errors" quantity. This is a conditional mean, so the same estimators apply. Reportable as a secondary number per system.
6. **Strata count under transfer.** Test whether more strata (K = 10, 20) help transfer more than they help within-system estimation, since source labels are plentiful (18,000 rows).
7. **Pandora-style value of labeling.** Decide per system whether paying for 300 labels is worth it given the transferred estimate's uncertainty. This needs a cost model the data do not provide, so it is left as a discussion point.

## Novelty check

Searched 2026-12-09 for about 10 minutes: the arXiv API (queries "prediction-powered" with transfer, shift, judge), arXiv abstract pages and one web search. The closest papers:

- Wilkins-Reeves, Darmon, Sinha. "Estimate Level Adjustment For Inference With Proxies Under Random Distribution Shifts." arXiv:2605.06484, May 2026. https://arxiv.org/abs/2605.06484
  - Treats the proxy-to-primary gap as a parameter-level random effect estimated from past domains. It can sit on top of PPI, and it uses a method of moments and a domain bootstrap.
  - Closest in mechanism. The between-system interval here is that idea. The abstract names no LLM-judge or multi-system evaluation data.
- Fisch, Deutsch, Maynez, Agarwal, Berant, Cohen, Globerson, Eisenstein. "CollabEval: Statistically Efficient Collaborative Model Evaluation via Matrix Completion." arXiv:2607.05046, July 2026. https://arxiv.org/abs/2607.05046
  - Uses historical runs of other models as control variates and keeps validity through target labels.
  - It never estimates with zero target labels and never measures how wrong a transferred judge correction is.
- Emmenegger, Stahler, Podimata. "Prediction-Powered Inference Across Many Tasks for AI Evaluation and Social Science Research." arXiv:2605.29249. https://arxiv.org/abs/2605.29249
  - Recalibrates the proxy across tasks, rectifies within each task, and needs labels in each task.
- Vadlamani, Chang, Parthasarathy, Paul. "Transfer Calibrated Prediction Powered Inference." arXiv:2609.34156, Sep 2026. https://arxiv.org/abs/2609.34156
  - Adapts a source-trained predictor with target labels.
- Li, Jiang, Zhang. "Multi-Source Prediction-Powered Inference." arXiv:2606.21232. https://arxiv.org/abs/2606.21232
  - Weights several pseudo-labeled sources and keeps a target gold set.
- Dorner, Nastl, Hardt. "Limits to scalable evaluation at the frontier: LLM as Judge won't beat twice the data." arXiv:2410.13341. https://arxiv.org/abs/2410.13341
  - Bounds label savings for within-target debiasing. Not cross-system.
- BayesPPI section 5.1.5 transfers the choice of K between tasks, not the rectifier.

Verdict: the random-effects interval is not new (arXiv:2605.06484). What no paper found does:

- measure on AttributedQA's 19 randomly labeled systems whether a score-stratified judge correction learned on other systems covers a new system with zero labels
- test whether strata absorb the cross-system bias
- show what judge-reranked systems do to it
- give the label cost of a check that decides when to fall back

The study is framed as a test of an existing idea on the papers' own data, with the stratification and the fallback rule as the parts added here. It is not framed as a new estimator.

## Chosen hypothesis

Mechanism:

- AutoAIS is a thresholded NLI score (AutoAIS equals nli_score > 0.5 on every row of RTR-10 and Post-6).
- If the human attribution rate given an NLI score bin is the same across systems, the judge's overall bias on a system is mostly a matter of where that system's scores fall. Then a correction learned per score bin on other systems should transfer.
- An unstratified (single-number) correction should not transfer, because it ignores the score distribution.
- Systems whose answers were chosen to maximize AutoAIS should break the per-bin calibration. Selecting answers on the judge's own score picks the judge's false positives, so human accuracy within a high-score bin drops.

Predictions that can be told apart:

- H-transfer: the stratified zero-label interval (between-system t interval) covers at least 15 of the 17 held-out systems. Its across-system RMS error is below the unstratified one; the paired bootstrap ratio's upper 95% bound is below 1.
- H-goodhart: on the two judge-reranked systems the stratified transfer overestimates the human rate (signed error above 0). Their errors are the largest two among the 19 systems.
- H-null (shared bias): stratified and unstratified errors are similar (ratio interval includes 1). In that case the score distribution does not explain the cross-system bias.
- H-fail: coverage of 13 of 17 or fewer, with misses not concentrated in the reranked systems.

The 50-label check measures how often a cheap test catches a bad transfer, at what label cost. This links to two questions: when an estimate is reliable enough to act on, and how to measure what a checker misses without the full answers.
