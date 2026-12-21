# Data and licences

## Data

- AttributedQA ratings, Google Research, https://github.com/google-research-datasets/Attributed-QA at commit 01f114b203ac98e9374471d26dba5e5e07f93409. Apache License 2.0.
  - `ratings.zip` sha256 ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4; unzipped `ratings.csv` sha256 fc534f1c812ed11b689550714cf5f1481d2a5f4179e6960882a7aee02e9f6d56 (67,716,882 bytes, 83,030 rows, 23 systems, 21,189 human labels).
  - Fields used: system_name, question (used only to align rows across systems), human_rating, auto_ais and nli_score.
  - Not copied into this repository. Download it from the commit above and check the hash; every runner takes its path as an argument.
- Subset used: the 19 systems whose 1,000 human labels are a random subset of the 3,610 questions. RTR-1, RTR-3, RTR-5 and RTR-7 have fewer, non-random labels and are excluded. The papers describe 1,000 human and 3,000 autorater labels per system; the release has 3,610 rows per system, so the unlabeled pool here is 2,610 rows.
- `results/` holds only numbers computed from the ratings (estimates, intervals, counts, hashes), no question or answer text.

## Software

| Component | Licence | Use |
|---|---|---|
| This study's code (`src/`, `scripts/`, `tests/`, `validate/`, `website/` except the files below) | MIT, `LICENSE` | everything we wrote |
| ppi_py 0.2.3 (ppi-python) | MIT | reference PPI and PPI++ intervals, installed from `environment/uv.lock` |
| glide-py 0.13.0 | Apache License 2.0 | reference stratified PPI estimator, installed from `environment/uv.lock` |
| numpy, scipy, pandas, statsmodels, scikit-learn, pytest | BSD or MIT family | installed from `environment/uv.lock` |
| tasteskill 2.5.1 statement moment (4 files under `website/public/kit/moments/`) | MIT | verbatim, listed in `THIRD_PARTY_NOTICES.md` |
| Big Shoulders and Literata variable fonts | SIL Open Font License 1.1 | self-hosted on the site |
| Lucide icons | ISC | inlined SVG |
| Vite, TypeScript | MIT, Apache License 2.0 | build tools only |

## Papers

The papers are cited, not redistributed: StratPPI (arXiv:2406.04291) and BayesPPI (arXiv:2405.06034).
