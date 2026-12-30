# Transferring an autorater's bias correction to a system with no labels

[Open the website](https://harsh-zero-label-calibration-study.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/zero-label-calibration-study)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

An independent study of "Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation" (StratPPI, NeurIPS 2024, arXiv:2406.04291) and its companion "Bayesian Prediction-Powered Inference" (BayesPPI, arXiv:2405.06034), on the released AttributedQA ratings.

## Question

Prediction-powered inference corrects an autorater's bias with a few hundred human labels from the system being evaluated. Can the correction for the AutoAIS judge, learned from other systems' human labels, give a usable interval for a new system's human attribution rate when that system has zero labels? When should a user fall back to labeling the system itself, and what does that cost in labels against within-system StratPPI at the same budget?

## Finding

Data: 19 systems answering the same 3,610 questions, 1,000 of which carry human labels drawn at random. Each of 17 evaluation systems is held out in turn and the correction is learned from the other 18. The 17 targets are a fixed cohort that share questions and overlapping source pools, so counts over them describe this cohort; their uncertainty comes from a question-level cluster bootstrap, and no interval here generalizes over systems.

- Coverage and width depend on the source pool. On the 15 targets that the judge did not rerank, the zero-label stratified band (K = 5 NLI-score bins), built from all 18 other systems, covered the 1,000-label human rate for 15 of 15 at a mean width of 0.149 (C1). With the two judge-reranked systems removed from the sources it covered 14 of the same 15 at 0.046, so two sources set most of the width and their removal costs one target (C34).
- The zero-label interval is a heuristic between-system prediction band on a fixed cohort: a t interval at the 95% level over the other systems' errors, not a nominal 95% interval (C35). Over all 17 targets the primary rule covered 16 of 17 at a mean width of 0.144; a count of 17 cannot separate 0.95 coverage from 0.85, so 16 of 17 is consistent with nominal coverage and also with under-coverage (C3).
- In a question-level cluster bootstrap with 10,000 resamples, the primary rule covered 16 of 17 targets in 9,869 resamples and 15 of 17 in 131, and all 15 non-reranked targets in every resample.
- RMS transfer error, per-bin over single-number correction: over 17 targets 0.728 (cluster bootstrap 95% interval 0.688 to 0.786) for the primary, 0.737 (0.696 to 0.793) without reranked sources, 0.713 (0.646 to 0.830) family-blocked. Over the 15 non-reranked targets only the primary's interval stays below 1 (0.696, 0.642 to 0.888); under family-blocking the advantage of stratification is unresolved (0.527 to 1.121).
- Family-blocked sources (no Post-* source for a Post target, no RTR-* source for an RTR target) covered 16 of 17 at a mean width of 0.135. Across 1,000 question-split evaluations the primary rule covered 15 or more of 17 in all 1,000, a mean of 15.98, at a mean width of 0.155.
- Check-then-act: a 50-label check accepted the zero-label interval for Post+auto_ais_reranking in 1,734 of 5,000 trials (34.7%), and that interval misses this system, so coverage was 0.635 (Wilson 0.621 to 0.648). A 100-label check accepted it in 6.6% of trials, coverage 0.908 (Wilson 0.899 to 0.915). Both rates come from a single judge-optimized system.
- Control beside it: within-system StratPPI with 300 target labels, drawn as a simple random sample and post-stratified. The first implementation is the sealed control of record: mean coverage 0.960 over the 17 targets at mean width 0.075, with Post-3 at 4,426 of 5,000 and Post-7 at 4,517 of 5,000 below nominal (C9). The paper's weighting convention (w_k = P(X in A_k), lambda unclipped, as in StratPPI section 4) gives 0.961 at width 0.074, with the same two targets below nominal (C43).
- Budget-matched fallback (AMENDMENT-4, run as AMENDMENT-5): a 50-label check that falls back to StratPPI at 300 labels spends 76.1 labels on average. On common draws it covered 0.9743 at width 0.1397 against 0.9383 at 0.1491 for StratPPI spending 76 labels directly, a paired difference of +0.0360 (0.0342 to 0.0378, trial randomness for these 17 systems) (C37). Its worst target covered 0.6348 (Post+auto_ais_reranking, 0.6213 to 0.6482) against 0.9232 for StratPPI's worst, Post-7 (C38). At 126 labels it trades about 20% more width for higher mean coverage.
- Matched-truth coverage against n (19 systems, Clopper-Pearson): StratPPI at the paper's convention reaches nominal coverage from 126 labels on (0.9516, 0.9494 to 0.9538) and covers 0.9304 at 76 (C40). The first implementation covers 0.9540 at 126 but 0.9409 (0.9385 to 0.9433) at 500, where the unlabeled pool is only 500 rows (C41). GLIDE skipped 4,762 and failed on 492 of 38,000 draws at 25 labels, and none from 76 on (C44).
- Width scales as 1/sqrt(n): median log-log slope -0.497 over the 17 targets; the empirical width-equivalent median of the zero-label band is 78.9 labels against 78.0 from the formula (C42). It counts labels by width only and says nothing about coverage.
- Reproduction: rerun with proportional allocation at the paper's convention, the StratPPI K = 10 width on RTR-10 at 300 labels is 0.0785 against about 0.078 in Figure 2 (coverage 0.9714, 0.9664 to 0.9758); the older 0.0808 came from a simple random sample (C36).
- Methods note on the control's Post-3 shortfall: with StratPPI's pool and BayesPPI's truth (the mean of 1,000 labels), Post-3 is below nominal in two implementations by the same author, 8,873 and 9,054 of 10,000 new draws. A paired nested audit inside each system's 1,000 labeled rows puts the truth-mismatch effect at -0.0020 (-0.0040 to -0.0001) at 300 labels for GLIDE, and at 83 labels, a low-label stress test, coverage is 0.9371 even against the matched truth. These analyses do not decompose the Post-3 shortfall; we read it as a difference in evaluation setup whose cause on Post-3 is not established.

All numbers come from `FINDINGS.md`; `CLAIMS.md` and `claims.json` give one line per claim (C1 to C44) with its evidence pointers. Withdrawn statements (the first delivery's Wilson interval over targets, "proportional allocation" for the control and the old Figure 2 point, "nominal 95%" for the zero-label band, the rank interval's 18/19 guarantee) are listed under Withdrawn in `FINDINGS.md`.

## What was reproduced, extended and measured

- Reproduced, partly (actual local execution, 5 resampling streams x 1,000 trials at n = 300 on RTR-10 and Post-6): the BayesPPI Table 2 width ordering (classical, then difference, then stratified) held on both systems in all 5 streams, but only 2 of 8 Table 2 widths fall within the pre-set 0.003 tolerance (C22). A post-hoc diagnosis suggests two Table 2 classical widths are Wald intervals; rounded values cannot establish it (C23). StratPPI Figure 2 Prop. at K = 10 is reproduced under proportional allocation (C36). Details in `BASELINE_FIDELITY.md` and the AMENDMENT-4 errata.
- Extended: leave-one-system-out transfer of the judge correction, stratified and unstratified, with a check-then-act fallback to within-system StratPPI, sealed before the run (`PROTOCOL.md`, `results/freeze.json`). Each amendment was sealed before its run: AMENDMENT-2 (StratPPI audit, family-blocked rule, question split, cluster bootstrap), AMENDMENT-3 (paired nested audit, factor ladder, question-level intervals, errata), AMENDMENT-4 (Figure 2 Prop. rerun, budget-matched fallback, matched-truth coverage sweep, 1/n width test, errata) and AMENDMENT-5 (the AMENDMENT-4 analyses rerun after a GLIDE exception stopped the first attempt; the failed run is kept).
- Validated: separately written validators in `validate/` import nothing from `src/` or `scripts/`. The first recomputed the primary count as 16 of 17 and passed 39 checks with 11 of 11 planted corruptions rejected. For AMENDMENT-2 it passed 59 of 59 with 13 of 13 rejected, for AMENDMENT-3 35 of 35 with 13 of 13, and for AMENDMENT-5 13 of 13 with 14 of 14, each on the run and the rerun. Earlier validator reports retain their failures. AMENDMENT-5 version 2 also increased its fresh-draw sample and replaced fixed width tolerances with estimated 4.5-sigma bounds after the first failure; its later pass uses that revised criterion and does not establish why the original discrepancy occurred. The 14 recorded AMENDMENT-5 mutation rejections include one validator exception, rather than 14 graceful diagnostic failures. See `validate/README.md` for the version history and validation limits.
- Clean reruns in fresh environments matched with 0 differences: the first delivery on 6,169 values, AMENDMENT-1 and AMENDMENT-2 on 6,434, AMENDMENT-3 on 88,054 and AMENDMENT-5 on 37,475 (`results/rerun.json`, 138,132 values).

## The application

`website/` is a static one-page site. Pick one of the 17 held-out systems, switch between the per-bin and single-number corrections and between the source rules, see the within-system control, the budget-matched fallback at 76 and 126 labels, the coverage sweep and the label checks, and export an audit record that `website/tools/check_export.py` accepts only when its values, data hash and claim ids match the results.

## Run it

CPU only. Python 3.13 and uv 0.11 or later.

```bash
cd environment && uv sync --frozen -p 3.13 && cd ..
# ratings.csv: AttributedQA ratings.zip at commit 01f114b203ac98e9374471d26dba5e5e07f93409,
# unzipped sha256 fc534f1c812ed11b689550714cf5f1481d2a5f4179e6960882a7aee02e9f6d56
environment/.venv/bin/python -m pytest -q tests
environment/.venv/bin/python scripts/baseline.py <ratings.csv> results/<new-dir>
environment/.venv/bin/python scripts/run_extension.py <ratings.csv> <new-run-name>
environment/.venv/bin/python scripts/run_amendment2.py <ratings.csv> <new-run-name>
environment/.venv/bin/python validate/validate_extension.py <ratings.csv> results/<run-dir> <out.json>
environment/.venv/bin/python validate/validate_amendment2.py <ratings.csv> results/<run-dir> <out.json>
python3 validate/clean_rerun.py <ratings.csv> <attempt>
python3 validate/compare_rerun.py <attempt>
python3 validate/clean_rerun_a2.py <ratings.csv> <attempt>
environment/.venv/bin/python scripts/run_amendment3.py <ratings.csv> <new-run-name>
environment/.venv/bin/python validate/validate_amendment3.py <ratings.csv> results/<run-dir> <out.json>
python3 validate/clean_rerun_a3.py <ratings.csv> <attempt>
environment/.venv/bin/python scripts/run_amendment5.py <ratings.csv> <new-run-name>
environment/.venv/bin/python validate/validate_amendment5.py <ratings.csv> results/<run-dir> <out.json>
python3 validate/clean_rerun_a5.py <ratings.csv> <attempt>
python3 validate/compare_rerun_a5.py <attempt>
environment/.venv/bin/python scripts/summarize_paper_corner.py
```

The extension runner refuses to start if the protocol seal is broken. The run wrappers refuse an existing run directory, but their shell exit status alone does not establish success; inspect the worker status and expected outputs as described in `scripts/README.md`. The summary helper `summarize_paper_corner.py` writes the fixed path `results/paper-corner-headline.json` in overwrite mode, so running it again replaces that saved summary. The extension took 293 s in the original run and 885 s in the clean rerun on this laptop; AMENDMENT-5 took 179 s and 183 s.

Site, from `website/`: `npm ci`, `npm run build`, `npm run check`, `npm run preview` (binds 127.0.0.1). `SITE_BASE` sets the base path.

## Evidence labels

`actual local execution` (run here), `clean rerun` (rerun from a fresh environment and matched), `separately implemented local validation`, `released-output replay` (computed from the released ratings), `authored diagnostic` (written after a result to explain it), `proposed` and `unrun` (not done). Each claim carries one label in `CLAIMS.md`.

## Limits

- 17 targets, one judge (T5-11B NLI), one dataset, and every system answers the same questions. The question split tests transfer to unseen questions inside this dataset; another judge or dataset is not tested.
- The between-system interval assumes systems are exchangeable. A system tuned against the judge breaks that: the primary's one miss is Post+auto_ais_reranking, the system reranked by the same judge.
- The method needs the per-bin mean residual to be about the same across systems.
- The zero-label boundary: the target contributes no labels to its correction, but its 1,000 labeled questions set its bin shares and its labels serve as the truth. A variant with bin shares over all 3,610 rows was not run.
- Truth is the mean of each system's 1,000 human labels, a finite sample. The nested audit shows this choice moves the within-system control's coverage, most on subsets whose score mean sits far from the population's, and the coverage sweep carries a finite-population effect that grows with the sampling fraction.
- The method transfers the per-bin mean residual E[Y - f | bin]; PROTOCOL.md's Hypothesis wording (a shared P(Y | bin)) is corrected by erratum in AMENDMENT-4.md.
- RTR-1, RTR-3, RTR-5 and RTR-7 are excluded because their labels are not a random subset.
- Within-system StratPPI at 50 labels returned NaN in 98 of 85,000 trials; with a nearest-stratum merge it covered 0.9237 (`AMENDMENT-1.md`).
- The rank interval covered 16 of 17 at mean widths of 0.247 (stratified) and 0.310 (unstratified), above the 0.20 width set in advance as a failure. The 18/19 distribution-free guarantee that PROTOCOL.md states for it does not hold for this leave-one-out construction and is withdrawn (erratum in AMENDMENT-3.md).
- The authors released no StratPPI code, and BayesPPI's "diem" package is not public, so the estimators here are reimplementations checked against ppi_py and GLIDE.

## Licences and credits

Our code is MIT (`LICENSE`). The AttributedQA ratings are Apache-2.0 from Google Research. ppi_py (MIT) and glide-py (Apache-2.0) are installed dependencies. Fonts, icons and the vendored statement moment are listed in `THIRD_PARTY_NOTICES.md`; data and licence details are in `DATA_AND_LICENSES.md`.

Built by Harsh Kashyap. An independent study, not affiliated with or endorsed by the paper's authors, Carnegie Mellon University or Google.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

## Published explorer

https://harsh-zero-label-calibration-study.dhruv249983.chatgpt.site

Source: https://github.com/Harsh23Kashyap/zero-label-calibration-study

The recorded study results and failed or superseded checks remain preserved. Source and manual review continue; publication does not certify a new-target confidence guarantee or a complete accessibility audit.

## Strict JSON exports

Some archived result files contain non-finite numeric values that strict JSON parsers reject. The [companion exports](interop/manifest.json) replace those values with `null` and record every original value and JSON Pointer. The original files and their evidence hashes remain unchanged. Verify the exports with `python3 tools/export_strict_json.py`.
