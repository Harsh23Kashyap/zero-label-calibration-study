# Paper selection: William W. Cohen (CMU)

Checked 2026-12-09. Authorship comes from the arXiv API author lists (export.arxiv.org) and the affiliations printed on each PDF's first page. Licenses come from LICENSE files read in shallow clones or through raw.githubusercontent.com.

Feasibility gate for this laptop: CPU or Apple MPS only, free tools only, no paid API, public data, and a scale at which the paper's effect still shows. Substance scores: scientific value (30), centrality to the professor's work (25), headroom for a new result (20), scale invariance (15), application and fit (10).

Chosen paper: Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation (StratPPI), NeurIPS 2024. The study brief fixed this paper in advance, and it passes the gate. Its companion, Bayesian Prediction-Powered Inference, supplies the exact AttributedQA numbers to reproduce (its Table 2 and Table 3).

## 1. Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation (chosen)

- Venue and year: NeurIPS 2024. arXiv:2406.04291v2 (3 Dec 2024). https://arxiv.org/abs/2406.04291
- Authors: Adam Fisch, Joshua Maynez, R. Alex Hofer, Bhuwan Dhingra, Amir Globerson, William W. Cohen. Cohen is author 6 of 6 (last). The PDF lists Google DeepMind for five authors and Google Research for Globerson. All six emails are google.com.
- Code: the authors did not release code (no repository is cited in the paper). Two licensed third-party implementations exist:
  - ppi_py (PPI and PPI++ mean estimators), MIT, https://github.com/aangelopoulos/ppi_py at commit 3d1f0c668444907b39bd045cb9dd38e479ce7dd6
  - GLIDE, `StratifiedPPIMeanEstimator`, Apache-2.0, https://github.com/EmertonData/glide at commit 36db64f75e60faa837117f81c7a6d97b1c7bafbb. Its docstring cites the StratPPI paper.
- Data: AttributedQA ratings, Apache-2.0, https://github.com/google-research-datasets/Attributed-QA at commit 01f114b203ac98e9374471d26dba5e5e07f93409 (ratings.zip, sha256 ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4). The README describes it as 83,030 rows (3,610 questions x 23 systems), each with a human AIS label or "-", AutoAIS Y/N, and the T5 NLI entailment score.
- Gate:
  - Authorship: pass.
  - Access: pass (arXiv PDF and LaTeX source).
  - Artifact: partial. There is no author code, but Algorithm 1 is complete pseudocode and two licensed libraries implement it.
  - Data: pass.
  - Compute: pass. The estimators are closed-form means and variances, so 1,000 trials at n = 300 take seconds on a CPU.
  - Scale: pass. The data are the paper's own data at full size. No model is run; the autorater scores are already in the release.
- Substance: scientific value 24, centrality 23, headroom 16, scale invariance 15, fit 10. Total 88.
- Notes found while checking the data:
  - Human labels in the released file total 21,189, not the README's 23,000.
  - 19 systems have exactly 1,000 human labels, all on the same 1,000 questions. Four systems have fewer: RTR-1 has 301, RTR-3 573, RTR-5 606 and RTR-7 709.
  - For those four, the labeled rows are not a random subset. Mean NLI score is 0.418 on RTR-1's labeled rows and 0.141 on its unlabeled rows. For RTR-10 it is 0.645 against 0.643.
  - The paper says AttributedQA "has 1000 human labels and 3000 autorater labels". For one system the release has 1,000 labeled rows and 2,610 unlabeled rows (3,610 autorater scores in total).

## 2. Bayesian Prediction-Powered Inference (companion, reproduction target)

- Venue and year: arXiv preprint, arXiv:2405.06034v1 (9 May 2024). https://arxiv.org/abs/2405.06034
- Authors: R. Alex Hofer, Joshua Maynez, Bhuwan Dhingra, Adam Fisch, Amir Globerson, William W. Cohen. Cohen is 6 of 6 (last). Same six people as StratPPI, but Hofer is first author.
- Code: the paper shows a sample of its internal package "diem" (Table 8). I did not find a public release. The stratified difference estimate is a K-bin weighted sum of difference estimates and is easy to reimplement.
- Data: the same AttributedQA ratings (Apache-2.0) and Seahorse.
- Gate: authorship, access, data, compute and scale pass. The artifact is the only gap (reimplementation needed).
- Substance: scientific value 21, centrality 20, headroom 14, scale invariance 15, fit 9. Total 79.
- Why it is kept: Table 2 gives exact AttributedQA widths at n = 300 over 1,000 trials:
  - AQA1 (RTR-10): classical 0.108, difference estimate 0.099, stratified K = 5 0.084
  - AQA2 (Post-6): classical 0.112, difference estimate 0.096, stratified K = 5 0.080
  - Table 3 coverage for the classical interval: 97.8 and 97.3

  These are better reproduction targets than StratPPI's Figure 2, which can only be read off a plot.

## 3. Multiple-Prediction-Powered Inference

- Venue and year: ICLR 2026, arXiv:2603.27414v1. https://arxiv.org/abs/2603.27414
- Authors: Charlie Cowen-Breen (MIT), Alekh Agarwal, Stephen Bates, William W. Cohen, Jacob Eisenstein, Amir Globerson, Adam Fisch. Cohen is 4 of 7, listed with Google DeepMind.
- Code: none cited in the paper (no repository link in the 45-page PDF).
- Data: Chatbot Arena, ProcessBench and a biography factuality set. The proxy labels come from Gemini 2.5 Pro and Flash runs.
- Gate: artifact fails. The autorater labels would have to be regenerated through a paid Gemini API, and no released labels were found.
- Substance: scientific value 25, centrality 18, headroom 14, scale invariance 8, fit 9. Total 74 (not eligible).

## 4. Pandora's AI Model Routing Box: Efficient Allocation with Costly Value Estimation

- Venue and year: arXiv preprint, arXiv:2608.20316v2 (Aug 2026). https://arxiv.org/abs/2608.20316
- Authors: Adam Fisch, Shubhendu Trivedi, Fantine Huot, William W. Cohen, Michael Kaisers, Mirella Lapata, Kate Larson, Jacob Eisenstein. Cohen is 4 of 8, listed with Google DeepMind.
- Code: none found (no repository link in the PDF).
- Data: 16,512 math problems, routed between Gemma3-4B and a larger model. The value estimators are fine-tuned transformers.
- Gate: artifact and compute fail. Rebuilding it needs fine-tuning and generations from several models, with no released scores.
- Substance: scientific value 24, centrality 17, headroom 15, scale invariance 6, fit 10. Total 72 (not eligible; backup only).

## 5. Watch Your Steps: Observable and Modular Chains of Thought

- Venue and year: arXiv preprint, arXiv:2409.15359v2 (2024). https://arxiv.org/abs/2409.15359
- Authors: Cassandra A. Cohen, William W. Cohen (CMU). Cohen is 2 of 2.
- Code: https://github.com/wwcohen/doctest-prompting has no LICENSE file (raw LICENSE requests on both common default branch names return 404). Code without a license may only be used privately.
- Data: BIG-Bench Hard (MIT).
- Gate: license and compute fail. The paper's main comparison uses frontier API models; on small open models its own table shows the method behind chain of thought.
- Substance: scientific value 20, centrality 22, headroom 14, scale invariance 5, fit 6. Total 67 (not eligible).

## 6. Semi-structured LLM Reasoners Can Be Rigorously Audited

- Venue and year: arXiv preprint, arXiv:2505.24217v2 (2025). https://arxiv.org/abs/2505.24217
- Authors: Jixuan Leng, Cassandra A. Cohen, Zhixian Zhang, Chenyan Xiong, William W. Cohen (CMU). Cohen is 5 of 5.
- Code: the paper points to the same doctest-prompting repository (no LICENSE file). The training code was not confirmed.
- Data: BBH, GSM8K, MATH500 and MedCalcBench, plus training traces from Claude models.
- Gate: compute fails. It needs supervised fine-tuning and RL on GPU clusters.
- Substance: scientific value 23, centrality 22, headroom 15, scale invariance 4, fit 8. Total 72 (not eligible).

## 7. Localizing and Correcting Errors for LLM-based Planners

- Venue and year: arXiv preprint, arXiv:2602.00276v3 (2026). https://arxiv.org/abs/2602.00276
- Authors: Aditya Kumar, William W. Cohen (CMU MLD). Cohen is 2 of 2.
- Code: none found. The paper cites the planning library tarski, not its own code.
- Data: generated planning domains.
- Gate: artifact and compute fail. Its results use DeepSeek V3 and Claude models.
- Substance: scientific value 20, centrality 20, headroom 13, scale invariance 5, fit 6. Total 64 (not eligible).

## 8. Coding LLMs Can Be Harnessed to Learn Interpretable Models from Data (CLIPPER)

- Venue and year: arXiv preprint, arXiv:2610.14006v1 (Sep 2026). https://arxiv.org/abs/2610.14006
- Authors: Aditya Kumar, Cassandra A. Cohen, William W. Cohen (CMU MLD and LTI). Cohen is 3 of 3.
- Code: https://github.com/Sylindril/CLIPPER (the repository page loads, but raw LICENSE requests on both common default branch names return 404).
- Data: eight public tabular benchmarks and text datasets.
- Gate: license and compute fail. The learner calls Gemini 3.1 Flash-Lite, a paid API. A local model would be a different learner from the one evaluated.
- Substance: scientific value 21, centrality 21, headroom 15, scale invariance 6, fit 6. Total 69 (not eligible).

## Why the winner won

StratPPI is the only candidate that passes every gate at the paper's own scale. The data, the autorater scores and the labels are all public under Apache-2.0, and the estimators are closed-form statistics. Reproduction can therefore be exact re-scoring of released outputs, with nothing approximated by a smaller model.

The companion BayesPPI paper gives exact three-decimal targets on the same data. MultiPPI and Pandora are closer to current work but depend on paid or fine-tuned model outputs that were not released.

The headroom is real. Both papers estimate one system at a time from that system's own labels, and neither asks whether a judge-bias correction learned on some systems carries over to a new system. The release has 23 systems on the same questions, and AutoAIS overstates human attribution by 15.0 points on Post+auto_ais_reranking (0.740 against 0.590 on its 1,000 labeled rows) but understates it by 5.5 points on Post-4 (0.431 against 0.486). That spread is what a cross-system study needs.
