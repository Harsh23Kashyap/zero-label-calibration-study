# Third-party notices

## Data and estimators
- AttributedQA ratings (ratings.zip), Google Research, Apache License 2.0: https://github.com/google-research-datasets/Attributed-QA. Read from the shared dataset cache, not copied into the package.
- ppi_py (MIT) and glide-py (Apache License 2.0), installed from the locked environment in environment/.

## Website
- Big Shoulders (variable), SIL Open Font License 1.1, through @fontsource-variable/big-shoulders, self-hosted at build.
- Literata (variable), SIL Open Font License 1.1, through @fontsource-variable/literata, self-hosted at build.
- Lucide icons (download, play, pause, circle-check, circle-x, rotate-ccw, chevron-down), ISC licence, inlined as SVG from lucide-static 1.68.0.
- Statement moment from tasteskill 2.5.1 by Leonxlnx, MIT licence (website/public/kit/moments/LICENSE.txt), https://github.com/Leonxlnx/taste-skill. Verbatim files:
  - website/public/kit/moments/moments.js
  - website/public/kit/moments/lib.js
  - website/public/kit/moments/word-highlight/moment.js
  - website/public/kit/moments/word-highlight/moment.css
- The toggle switch pattern follows the /ui kit toggle-buttons component (exclusive group, aria-pressed), rewritten for this page.
- Design review method: unslop guide and token reference by Damir Sokolovsky, CC BY 4.0, used for the review recorded in website/UNSLOP_REVIEW.md; no code or text copied.
- Site checks: the tasteskill 2.5.1 finish gate and checker scripts (MIT) and the /ui verify.mjs were run from the skill folder against the built page; none of their files are in the package.
- Build tools: Vite (MIT) and TypeScript (Apache License 2.0), development dependencies only.

The original font and icon license texts are included in website/public/licenses and copied into the built website.
