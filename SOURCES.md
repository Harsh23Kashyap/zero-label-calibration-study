# Sources

All sources were accessed on 2026-12-09.

## Papers

- Fisch, Maynez, Hofer, Dhingra, Globerson, Cohen. "Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation." NeurIPS 2024.
  - arXiv:2406.04291v2, https://arxiv.org/abs/2406.04291
  - PDF sha256 9fab73121e60b8c2635a123c82189f52c7f3d4b5f282dc457c2939ad84e4955d. LaTeX source bundle from https://arxiv.org/e-print/2406.04291.
  - License: arXiv non-exclusive distribution. Kept privately, not redistributed.
  - Used for: the method, Algorithm 1, the evaluation protocol, Figure 2 targets and the stated limitations.
- Hofer, Maynez, Dhingra, Fisch, Globerson, Cohen. "Bayesian Prediction-Powered Inference." Preprint.
  - arXiv:2405.06034v1, https://arxiv.org/abs/2405.06034
  - PDF sha256 26d883d3f8beda0236176c3c63bb70c56728bbdbec15e4fd8bbdfba7501470f3.
  - Used for: exact AttributedQA targets (Table 2 widths and Table 3 coverage at n = 300), and the identity of the two AttributedQA systems (RTR-10 and Post-6, footnotes 4 and 5).
- Angelopoulos, Bates, Fannjiang, Jordan, Zrnic. "Prediction-powered inference." Science 382(6671), 2023. doi:10.1126/science.adi6000. Cited as the origin of PPI; not reproduced.
- Angelopoulos, Duchi, Zrnic. "PPI++: Efficient prediction-powered inference." arXiv:2311.01453. Origin of power tuning; read through its reference implementation in ppi_py.
- Bohnet et al. "Attributed Question Answering: Evaluation and Modeling for Attributed Large Language Models." arXiv:2212.08037. Describes the dataset and the AutoAIS rater.
- Candidates checked for SELECTION.md, through PDFs and the arXiv API:
  - arXiv:2603.27414 (Multiple-Prediction-Powered Inference, ICLR 2026)
  - arXiv:2608.20316 (Pandora's AI Model Routing Box)
  - arXiv:2409.15359 (Watch Your Steps)
  - arXiv:2505.24217 (Semi-structured LLM Reasoners Can Be Rigorously Audited)
  - arXiv:2602.00276 (Localizing and Correcting Errors for LLM-based Planners)
  - arXiv:2610.14006 (Coding LLMs Can Be Harnessed to Learn Interpretable Models from Data)
  - arXiv:2610.22201 and arXiv:2606.02994 were seen in the author listing and not shortlisted.
- arXiv API author listing: https://export.arxiv.org/api/query?search_query=au:%22William+W.+Cohen%22 (used for author positions and dates).

## Data

- AttributedQA ratings, https://github.com/google-research-datasets/Attributed-QA, commit 01f114b203ac98e9374471d26dba5e5e07f93409. License Apache-2.0 (LICENSE file read).
  - ratings.zip sha256 ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4. Unzipped ratings.csv sha256 fc534f1c812ed11b689550714cf5f1481d2a5f4179e6960882a7aee02e9f6d56 (67,716,882 bytes, 83,030 rows, 23 systems).
  - Stored in the shared cache at cache/datasets/attributed-qa/, outside the package.
  - Used for: human AIS labels, AutoAIS decisions and NLI scores for every system.

## Code

- ppi_py, https://github.com/aangelopoulos/ppi_py, commit 3d1f0c668444907b39bd045cb9dd38e479ce7dd6. License MIT (LICENSE file read). Also on PyPI as ppi-python 0.2.3.
  - Used for: the reference PPI and PPI++ mean intervals (`ppi_mean_ci`, `_calc_lam_glm`, lambda clipped to [0, 1]).
- GLIDE, https://github.com/EmertonData/glide, commit 36db64f75e60faa837117f81c7a6d97b1c7bafbb. License Apache-2.0 (LICENSE file read). Docs at https://glide-py.readthedocs.io/.
  - Used for: a second, independent stratified PPI++ implementation (`StratifiedPPIMeanEstimator`).
  - Note: its stratum weights are (n_k + N_k) / (n + N) and its lambda is not clipped. The paper takes weights from P(X in A_k).
- Attributed-QA evaluation.py (same repository and commit, Apache-2.0). Read for column meaning only; not run.

## Professor pages (identity only)

- https://www.cs.cmu.edu/~wcohen/
- https://wwcohen.github.io/
