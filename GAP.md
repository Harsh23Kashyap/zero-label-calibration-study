# Gap analysis

## Demonstrated

- StratPPI (arXiv:2406.04291v2) and its companion BayesPPI (arXiv:2405.06034v1) estimate one system's mean human rating from n human labels plus autorater scores on every row. They split rows into strata by autorater score and correct the autorater's bias separately in each stratum.
- On AttributedQA, the stratified estimators narrow the interval compared with classical and plain PPI.
  - BayesPPI Table 2 at n = 300, mean 95% width: classical 0.108, difference estimate 0.099, stratified K = 5 0.084 on RTR-10. On Post-6: 0.112, 0.096, 0.080.
  - StratPPI Figure 2 shows the same ordering, with K = 10 strata, Neyman-style allocation, and widths read off the plot.
- Coverage stays near or above the nominal 95%. BayesPPI Table 3 gives 97.3 to 99.0 for the untuned methods. Its truth is the mean of the same 1,000 labels that the trials subsample, which pushes coverage above 95%.
- Assumptions in both papers:
  - Labeled rows are a random sample of the system's rows (stratified random sampling for StratPPI).
  - Strata are fixed before labeling.
  - Every estimate uses labels from the system being evaluated.

## Reproducible here

- The released ratings.csv holds every quantity the AttributedQA experiments use for all 23 systems: human AIS label, AutoAIS decision and NLI score. This is the paper's data at full scale, and no model has to be run.
- 19 systems share the same 1,000 randomly labeled questions out of 3,610. RTR-10 and Post-6 are the two systems in the papers.
- Every estimator is a closed-form mean and variance, or a 10,000-draw Monte Carlo for the Bayesian version. Thousands of trials take minutes on one CPU core.
- Not reproducible:
  - the authors' "diem" package (not public)
  - the exact "3000" unlabeled split the papers describe (the release has 2,610 unlabeled rows per system)
  - StratPPI Figure 2 values beyond plot reading

## Weakness

1. Per-system labels. Each new system needs its own few hundred labels, even though the same judge has already been checked against humans on other systems answering the same questions. Neither paper asks how much of the judge's bias is a property of the judge (shared across systems) and how much is a property of the system.
2. The judge's bias differs a lot by system. On the 1,000 labeled questions, AutoAIS minus the human rate ranges from +15.0 points (Post+auto_ais_reranking) to -5.5 points (Post-4). The two most inflated systems are the two whose answers were reranked by AutoAIS. Optimizing against the judge is the case the StratPPI introduction warns about. The papers do not test any system other than their best two.
3. Coverage in Table 3 is measured against a finite-sample truth taken from the same rows the trials resample. No interval is given for the coverage numbers.
4. The four selectively labeled systems (RTR-1, RTR-3, RTR-5, RTR-7) break the random-labeling assumption and are not discussed.

## Prior work

The closest papers (searched 2026-12-09; links in IDEAS.md):

- Wilkins-Reeves, Darmon, Sinha (arXiv:2605.06484, May 2026) model the proxy-to-primary gap as a random effect across past domains and add its variance to a new domain's interval. Their method can sit on top of PPI, and they estimate the effect with a method of moments and a domain bootstrap. The between-system interval used here is the same idea. The new part of this study is applying it to judge-based LLM evaluation with score strata, and testing when it breaks.
- CollabEval (Fisch, Deutsch, Maynez, Agarwal, Berant, Cohen, Globerson, Eisenstein; arXiv:2607.05046, July 2026) uses historical runs of other models on the same prompts as control variates. It still needs labels on the target model, and its validity comes from those labels. It does not ask what a zero-label correction can achieve.
- Emmenegger, Stahler, Podimata (arXiv:2605.29249) recalibrate the proxy across tasks but rectify within each task.
- TC-PPI (arXiv:2609.34156) adapts a source-trained predictor using target labels.
- Multi-source PPI (arXiv:2606.21232) weights several pseudo-labeled sources.
- Dorner, Nastl, Hardt (arXiv:2410.13341) bound how many labels a judge can save when it is no better than the evaluated model.
- BayesPPI section 5.1.5 tunes K on some tasks and applies it to others. That transfers a hyperparameter, not the bias correction.

None of these measures, on real LLM evaluation data with many systems on shared questions, how well a judge-bias correction learned on other systems covers a new system with no labels. None asks whether score strata absorb the cross-system bias, or whether systems tuned against the judge break it.

## Outcomes

- Useful: either of two results counts.
  - A stratified correction transferred from the other systems gives zero-label 95% intervals that cover at least 15 of 17 held-out systems. The study reports their width and the labels saved compared with within-system StratPPI at n = 300.
  - The transfer fails, and the failures are concentrated in a nameable group (the judge-reranked systems) that a 50-label check catches at a measured rate.
- Tie: coverage of 14 of 17. Also a tie if stratified and unstratified transfer cannot be told apart (the bootstrap interval on their error ratio includes 1).
- Failure of the idea: coverage of 13 or fewer of 17 with no identifiable group, or an interval so wide (above 0.20) that it saves no labels compared with classical at n = 300.
- Failure of the study: the baseline does not reproduce the papers' ordering. In that case the extension is not run.
