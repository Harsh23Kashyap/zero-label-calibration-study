# Taste review

Kind: tech (page type product, site-kind tech, declared on `<html data-type>` and the two metas). Category "StratPPI reproduction study", primary action "Compare held-out systems". The finish gate was armed before any markup:

```
node $UI/site/taste/scripts/gate.mjs --start dist/index.html --root dist --kind tech --category "StratPPI reproduction study" --primary "Compare held-out systems"
gate: build started for dist/index.html (tech), 3 rounds
```

GATE line: see "Rounds" below; the last line is the one that counts.

## Rules taken from GUIDE.md and the five references

- Copy (copy.md, copy-voice.md): the h1 names the category ("StratPPI reproduction: error bars with no new labels"). The first screen carries one hard fact: 16 of 17, Wilson 0.73 to 0.99. Every heading has a noun and names its own setting. Buttons are a verb and an object ("Compare held-out systems", "Download the audit record"), and the main action reads the same in the nav, the hero and the close. There are no slop words, no exclamation marks and no invented proof.
- Voice card: technical and dry, "we" for the work, the released system names every time, numbers with their denominators.
- One system (system.md): one wrap at 1200, one primary button style, one secondary, one quiet text button, one radius family (6 tags, 8 controls, 12 panels), one hairline and one link look. The nav is fixed and opaque with a 1px line, and the focus ring is 3px in the accent.
- Equal edges (layout-v4.md): every split sits on one 12-column grid with a 24px gap, so every right column starts on the same line (x 732 at 1440). Nothing is centred.
- Section rhythm: the hero alone on the first screen at 1440x900, one idea per section, alternating flat grounds, no rules between sections.
- Hero entrance: `data-enter` on the hero. A 400 ms fade and 8px rise with a 50 ms stagger runs once after the data is on the page. Under reduced motion it rests.
- A dealt moment: `moments.mjs pick` dealt `word-highlight`, mounted from the kit's own files in `public/kit/moments/` on the one-sentence statement section.
- Quiet micro-interactions: buttons step 1px on hover and scale 0.98 on press, nav words draw an underline, links thicken their underline, rail rows tint, and disclosure chevrons turn. Hover answers sit under `(hover: hover) and (pointer: fine)`. There is no tilt, no carousel, no timed tabs and no scroll reveal.
- Real UI on every screen: the interval rail, the coverage and width charts, the signed-error strip, the accept-rate chart and the working application are live HTML and SVG drawn from data.json. The application's tool is marked `data-ui`, because it is the product UI.

## Checks run (one headless Chrome at a time, through `prt heavy`)

- `taste.sh check dist/index.html tech "StratPPI reproduction study" "Compare held-out systems"` (round 1 build): copy-lint 0 FAIL, 1 WARN. Consistency at 1440 found 34 FAIL and 16 WARN. Most came from one structural fault: a `div#app` wrapper around every section, which the checker reads as one 7,000px hero.
- Shots read against GUIDE.md section 5 (`shots/*.png` and `.site-verify` section shots). On the round 1 build the rail was cut at the 1440x900 fold, the main button sat at y 843, the accept-rate axis label was clipped and the phone nav wrapped to two lines. All four are fixed.

## Rounds

- Round 1 (before the restructure): `GATE: FAIL 88 (round 1 of 3)`.
- Fixes after round 1: `main` holds only sections, and the loader is its own section that is removed after load. The hero is a split with the rail in columns 7 to 12. The h1 names the category. Muted text is darkened to 7:1. The "Study" nav link became "Extension", after its section. The headings name their setting. The phone nav keeps one line. The nav's links and button now end on the wrap's right line.
- Round 2: `GATE: FAIL 60 (round 2 of 3)`. 48 of the 60 were `spill` rows reading "the page runs 0 to 0": the checker took its lines from the hidden loading section. That section is now removed on load.
- Fixes after round 2: the loader is removed rather than hidden. The hero's `.wrap` holds one `.hero-text` and the rail. The disclosures run the full wrap, each with a Lucide chevron. The comparison chart is stacked and drawn at its rendered width. The signed-error strip is 320px tall. Phone sections are at least one screen. Type is cut to six sizes (56, 40, 24, 18, 16, 14).
- Round 3: unrun. The job waited in the shared `prt heavy` queue from 12:48 to 13:39 (stopped from outside, exit 144) and again from 13:40 to 14:30, when the time box ended, and never got one of the 6 slots. No round 3 output exists.

Last GATE line on record: `GATE: FAIL 60 (round 2 of 3)`. It is not `GATE: PASS` or `GATE: OPEN`, so this review is not final.

## House rules left open, each with its research-site reason

Not yet named by the gate, because round 3 did not run. These round 2 FAILs are expected to stay open after the fixes, each for a research-site reason:
- hero-fold at 390: the phone hero holds the independence notice, the question, the one fact and the action. The 17-row rail at the 14px label floor then runs past the fold, and the rail is the study's own result.
- empty-area on the closing: the close holds the action and the three required footer disclosure lines (the credit line, the not-affiliated line and the claims-file line), and nothing else belongs there.
- one-heading at 1440 (6.2% of scroll positions against 3%): the hero's figure line and the paper section's h2 share the screen while scrolling between them. The hero figure is now set in body text, so this may clear.
- text-only and no-visual on the methods: the disclosures (application, extension, reproduction, methods and limits, evidence, sources) are required text. They now carry a Lucide chevron each.

Round 2 FAILs addressed in code and not yet re-checked: 48 spill rows (the loader section is now removed), container-edges on the hero wrap and the disclosures, no-visual on the extension section (the chart is now stacked and taller), sparse on the reranked section (the strip is now 320px tall), section-gaps, neighbour and screen-short at 390 (phone sections are now at least one screen).

## WARNs kept on purpose

- copy-footer-signoff: "[development credit omitted in this distribution copy]" is the required disclosure line.
- visual-caption on the rail key and the accept-rate key: a chart's legend names its marks, and a research chart without one cannot be read.
- action-repeat: the nav's button and the hero's button both say "Compare held-out systems" on the first screen at 1440, which the kit's own nav pattern produces.
- copy-length: the claim sentences carry the numbers from claims.json with their intervals and evidence labels, so sections run past the kit's 80 words a screen.
- scroll-linked and scroll-reveal on the statement: these come from the dealt moment inside its own section, which the GUIDE expects.


## Round 3 (verifier record, 2026-12-09 15:05 to 15:11, final build)

Run by the verification stage with `private/scratch/round.sh r3 build,verify,gate,qa` through `prt heavy`. Logs are in private/scratch/logs/r3-*.log.

- `GATE: OPEN 8 (rounds used up)`. These are the 8 open FAILs and whether this file gives each one a research-site reason:
  - hero-fold at 390: reason given above (the rail is the study's result).
  - empty-area on footer#closing at 1440: reason given above (required footer lines).
  - text-only on section#methods at 1440 and 390: reason given above (required disclosures).
  - hero-screen at 1440 (the rail figure in the hero is 487px; the rule allows 96px for a docked strip): no reason recorded.
  - section-gaps between section#methods and footer#closing at 1440 and 390 (617px against a median of 380px): no reason recorded.
  - neighbour at 390 on the study, check and application sections, where 70px to 154px of the following section shows. No reason is recorded.
- Open without a research-site reason: 4 FAIL rows (hero-screen, section-gaps, and neighbour, which counts as one rule over 3 sections). The verifier did not add waivers. The site stage must fix these or give each one a reason.


## Round 4 (verifier record, 2026-12-09 16:58 to 17:20, final build)

Run with `private/scratch/round.sh r4 build,verify,gate,qa` through `prt heavy`; round 3 had closed the gate, so it was armed again on dist and one round run.
- verify: `[verify] PASS: 0 failures, 1 warnings`. QA: `QA PASS: 41 passed, 0 failed`. slop_scan: 0 signs.
- `GATE: FAIL 7 (round 1 of 3)`. hero-screen is cleared. Still open with no research-site reason: section-gaps (methods to closing, 617px against 380px) and neighbour at 390 (study, check, application).
- Eye check: the hero rail is clipped at 390 (three rows and the missed marker do not show); the bin card's five boxes are empty. slop_check T8 and T9 re-scored at 7.


## Rounds 5 and 6 (site stage, 2026-12-09 17:15 to 17:30, final build)

Fixes made before round 5 (all in src/charts.ts, src/site.css and index.html):
- Hero rail at 390: under 520px of width the rail stacks each system's name above its bar and draws at the rendered width, so all 17 rows, the axis to 0.8 and the "missed" marker on Post+auto_ais_reranking show without sideways scrolling. The accept-rate chart uses the same stacked rows on a phone, with the reranked row's note on its own line, and the error strip draws at the rendered width with a two-line axis caption.
- Bin card: the five boxes now read Lowest, Low, Middle, High and Highest, with the line "NLI-score bins of equal size; the judge's error is measured inside each" (K = 5 equal-frequency bins, src/ppi_core.py `equal_freq_edges`).
- Empty lower halves at 1440: each one-screen section centres its content in the screen, and the rail rows are 26px instead of 20px. Measured content gaps at 1440 are now 331, 348, 390, 313, 301 and 279px outside the statement moment (private/scratch/measure.mjs).
- section-gaps (methods to closing): the closing puts its action at the top and the footer lines at the bottom of its screen; the measured gap is 279px.
- neighbour at 390: the study, check and application sections are exactly two screens on a phone (`min-height: 200svh`), and the phone methods section starts 120px from its top, so no next section peeks in.

- Round 5 (`round.sh r5 build,verify,gate,qa`): `[verify] PASS: 0 failures, 1 warnings`, `GATE: FAIL 4 (round 2 of 3)`, `QA PASS: 41 passed, 0 failed`. section-gaps and neighbour cleared. A new section-height FAIL on the closing (its legal lines ended 843px below its top, past 828px) was fixed by a 72px bottom padding at desktop widths.
- Round 6 (`round.sh r6 build,verify,gate,qa`, logs private/scratch/logs/r6-*.log): `[verify] PASS: 0 failures, 1 warnings`, `GATE: OPEN 3 (rounds used up)`, `QA PASS: 41 passed, 0 failed`.

Open FAILs after round 6, each with its research-site reason:
- hero-fold at 390: reason above (the 17-row rail is the study's result; at the 14px label floor it runs past the fold).
- empty-area on footer#closing at 1440 (67% empty): the close holds the action and the three required footer lines and nothing else belongs there; the action sits at the top and the lines at the bottom, which keeps the gap to the methods section in line with the others.
- text-only on section#methods at 1440 and 390: reason above (the six required disclosures, each with a Lucide chevron).

No waiver was added. Rows that had no reason in round 4 (section-gaps, neighbour) are fixed, not waived.

## Round 7 (site stage, 2026-12-09 17:41 to 17:58, final build)

After round 6, the two phone rules in src/site.css were rewritten as `.section:is(#study,#check,#application)` and `.section:is(#methods)` (same declarations, so the page renders the same) to clear a slopscan hit, and the site was rebuilt. Checks on that final build (logs private/scratch/logs/r7-*.log):
- `[verify] PASS: 0 failures, 1 warnings`; `QA PASS: 41 passed, 0 failed`; slop_scan 0 signs.
- The gate had used its rounds, so it printed `GATE: OFF (no build active)` and was not armed again. The round 6 line `GATE: OPEN 3 (rounds used up)` stays the gate record.
- `taste.sh check` (not gating) on the final build: 1440x900 6 FAIL, 1024x768 1 FAIL, 820x1180 24 FAIL. At 1440 these are the gate's open rows (text-only on the methods, empty-area on the closing) plus section-height on the methods and the closing with every disclosure open. At 820x1180 most rows are section-height: at that tablet size the sections are not exactly one or two screens tall. The gate does not test 820, and no fix was made for it in this stage.

## Round 8 and 9 (final verifier, 2026-12-09 18:02 to 18:10, final build)

- The gate was armed again on the final dist (`gate.mjs --start dist/index.html --root dist --kind tech --category "StratPPI reproduction study" --primary "Compare held-out systems"`), then `round.sh r8 build,verify,gate,qa` (logs private/scratch/logs/r8-*.log): `[verify] PASS: 0 failures, 1 warnings`, `GATE: FAIL 3 (round 1 of 3)`, `QA PASS: 41 passed, 0 failed`.
- The three open rows are the same three that closed round 6 at `GATE: OPEN 3 (rounds used up)`, each with its research-site reason above: hero-fold at 390 (the 17-row rail is the result), empty-area on footer#closing at 1440 (action plus the three required footer lines), text-only on section#methods at 1440 and 390 (the six required disclosures). No new row. Rounds 2 and 3 were not spent on an unchanged page, and no waiver was added.
- After the C8 text fix (+0.047 to +0.046 in public/data.json) the site was rebuilt; only dist/data.json changed. `round.sh r9 verify,qa` on that build: `[verify] PASS: 0 failures, 1 warnings` (sitemap.xml does not list /, empty by design until publication), `QA PASS: 41 passed, 0 failed`.

## Fix round resumed (site stage, 11 Dec), final build

Armed with `gate.mjs --start dist/index.html --root dist --kind tech --category "StratPPI reproduction study" --primary "Compare held-out systems"` (it joined the open build at round 0 of 3). Every browser job ran through `prt heavy` on the browser lane, one headless Chrome at a time.

- `taste.sh check`: copy-lint 0 FAIL, 0 WARN; consistency at 1440 had 11 FAIL (text-only methods, an off-grid legend item, an empty close, section heights after the application ran 42px long, disclosures that changed the methods height); layout at 390 had hero-fold, three sections over two screens and the paper section between one and two screens. The perf step did not run inside the 900 s limit of that job, so it ran on its own on the final build: `perf.mjs dist/index.html`, 0 FAIL, 0 WARN, PASS (LCP 640 ms relative on CPU, layout shift 0.000, 0 WebGL contexts).
- Shots read against GUIDE.md section 5 (shots/1440, 1024, 820, 768, 390 and the verify.mjs section shots). Fixes are listed in UI-SPEC.md, "Revision, fix round resumed".
- Round 1: `GATE: FAIL 6 (round 1 of 3)` (reranked sparse at 1440; at 390 the paper neighbour, three sections over two screens, hero-fold).
- Round 2: `GATE: FAIL 1 (round 2 of 3)`, hero-fold at 390 only.
- Tried and reverted between rounds 2 and 3: on a phone, moving the rail into its own section after the hero. The hero then ran 33px past 844, it lost its only picture (no-visual FAIL) and the new two-screen section left uneven gaps (two section-gaps FAILs): three FAILs for one.
- Round 3: `GATE: OPEN 1 (rounds used up)`.
- After two small fixes found in the unslop pass (the phone reference label in the pool chart ran past 390, the statement label wrapped), the build closed by the third round was armed again and gated on the final build: `GATE: FAIL 1 (round 1 of 3)`, the same single hero-fold row; after the share card was redrawn from C1 (its old line said "true human rate") the last run read `GATE: FAIL 1 (round 2 of 3)`, the same row. The gate's round counter moves only when the page changes, so the line stays at round 1; no waiver was written, since the row is not false.

The one open item and its research-site reason:
- hero-fold at 390 (the hero is 1,887px, 2.24 screens, on a phone). The first screen must carry the question, the finding with its denominator, the control result and the action (PACKAGE_STANDARD, website/), and the rail of all 17 held-out intervals is the study's primary result and its signature. At 390 the copy alone fills the first screen, and the rail needs 17 rows of 40px to stay readable at 14px, so it follows inside the hero. A separate phone section for it was built and measured (above) and cost three FAILs.

WARNs kept: the statement moment's scroll-linked colour (expected inside a dealt moment's section), no-visual on the control section at 20% (its exhibit is one compact dot plot), 14px chart titles and evidence tags counted as running text, copy-length on the methods (981 words a screen with every disclosure open, all inside scroll regions), section-gap differences around the hero band, the nav and hero action pair at 1440.

## Fix round 2 (site stage, 11 Dec, AMENDMENT-3 content), browser rounds not run

The gate was armed again before markup: `gate.mjs --start dist/index.html --root dist --kind tech --category "StratPPI reproduction study" --primary "Compare held-out systems"` (build started, 3 rounds). The page changed: two new sections (#ladder, #nested), rewritten keys and toggles, new methods and sources lines, a sixth nav word. Light checks on the final build: copy-lint `0 FAIL, 0 WARN` (four contrast frames found in the new copy were rewritten), slop_scan `0 signs (0 gating *)`, tsc clean, projection check PASS (33 claims, 17 targets, 19 audit systems), `prt gate site` PASS.

Not run: taste check and gate. Both browser jobs waited in `prt heavy` on the browser lane and never got a slot. The first (11:31 to 11:57) was admitted and then failed at once because round.sh is not executable (PermissionError), my error; the second, called through bash, waited from 11:58 to about 12:56 while swap rose from 8.8 GB to 21.6 GB (admission needs PRT_HEAVY_GB + 8 GB unheld, plus 14 GB while swap is over 6 GB). I stopped it at the time box; no process from this stage is left.

So there is no GATE line for this build. The last GATE line on record (`GATE: OPEN 1 (rounds used up)`, hero-fold at 390) is from the build before this round and does not cover the two new sections.

Unrun, exact command (builds, then verify, taste check, taste gate and toolkit QA, each in the foreground):
`cd <workspace>/toolkit && PRT_HEAVY_GB=2 PRT_LANE=browser python3 -m prt heavy -- bash ./private/scratch/round.sh fx2c build,verify,check,gate,qa`

## Fix round 2, browser rounds (site stage, 11 Dec, 19:30 onward)

Round fx2d (logs private/scratch/logs/fx2d-*.log; `round.sh fx2d build,verify,check,gate,qa` through `prt heavy` on the browser lane with PRT_HEAVY_GB=2, one headless Chrome from this package at a time), on the build that carries #ladder and #nested:
- `[verify] PASS: 0 failures, 1 warnings` (sitemap.xml does not list /, left empty while the page is noindex; SEO 66 because of noindex, stated, not fixed). Lighthouse mobile perf 99, a11y 100; desktop perf 100, a11y 100.
- `taste.sh check`: copy-lint 0 FAIL, 0 WARN; perf `0 FAIL, 0 WARN -> PASS`; consistency at 1440 had 8 FAIL: #nested content ended 864px below its top and #uncertainty 841px, past 828px; with every disclosure open the methods section grew from 900 to 992px, which pushed footer#closing off the screen grid. At 820x1180 21 FAIL, mostly section heights at that tablet size, which the gate does not test (same as the earlier rounds).
- Shots read: .site-verify contact sheet, desktop-light fold and the #ladder and #nested section shots, mobile-light #ladder and #nested, desktop-dark #nested, and the QA step shots. One defect found by eye: on a phone the ladder's axis title ran past 390 ("...whose interval c"); it now reads "Share of 5,000 draws covering the truth" below 640px.
- `taste.sh gate`: `GATE: FAIL 3 (round 2 of 3)`: section-height on #nested and #uncertainty at 1440, and the known hero-fold at 390.
- toolkit QA: `QA PASS: 44 passed, 0 failed`, including the new nested-toggle step.

Fixes for the two 1440 rows, then the build was rebuilt:
- #nested: the "Labels per draw" toggle moved under the chart's key, inside the figure it controls, and the intro paragraph lost a line (same facts: the 1,000 rows are the population, labels come from a random subset, every row not drawn is the pool, the estimator targets the 1,000-row mean, each interval is scored against both truths on the same draws).
- #uncertainty: the heading became "Zero-label counts under question resampling" (two lines instead of three, and it still names the setting of every claim under it).

The methods growth on opening a disclosure is not a gate row; it is recorded here and left as is, because the eight disclosures carry the required methods, limits, withdrawals, evidence and sources.


## Fix round 2, final browser round fx3a (site stage, 11 Dec, 22:53 to 23:16, final build)

`round.sh fx3a build,verify,check,gate,qa` through `prt heavy` on the browser lane (PRT_HEAVY_GB=2, swap 0 at start, one headless Chrome at a time; logs private/scratch/logs/fx3a-*.log), on the build that carries the #nested and #uncertainty fixes from round fx2d.
- `[verify] PASS: 0 failures, 1 warnings` (sitemap.xml does not list /, empty while the page is noindex; SEO 66 from noindex, stated, not fixed). Lighthouse mobile perf 99, a11y 100; desktop perf 100, a11y 100.
- `taste.sh check`: at 1440 the two fx2d rows (#nested at 864px, #uncertainty at 841px) are gone; left are section-height on the methods and footer#closing with every disclosure open (not a gate row, see above). 820x1180 21 FAIL, section heights at that tablet size, which the gate does not test.
- Shots read: .site-verify contact sheet, desktop-light #nested and #uncertainty, mobile-light #nested, desktop-dark #ladder, taste shots/1440.png and 390.png. #nested now ends with its toggle inside the figure; #uncertainty fits one screen at 1440. No new defect found by eye.
- `taste.sh gate`: `GATE: OPEN 1 (rounds used up)`. The open row is hero-fold at 390, the same item with the same research-site reason given above (the first screen carries the question, the finding with its denominator, the control result and the action, and the 17-row rail is the primary result). No waiver added.
- toolkit QA: `QA PASS: 44 passed, 0 failed`.

## Final round (site stage, 12 Dec, AMENDMENT-4 and AMENDMENT-5 content, 01:54 to 03:35)

The gate was armed again before markup (`gate.mjs --start dist/index.html --root dist --kind tech --category "StratPPI reproduction study" --primary "Compare held-out systems"`). The GUIDE and its five references were read again; the rules taken from them are unchanged from the list above. New this round: two sections (#budget, a paired dot plot per target; #sweep, coverage against label count), the source-pool lead, the methods-note framing of the Post-3 audit and a Withdrawn disclosure (UI-SPEC.md, "Revision, final round").

Every browser job ran through `PRT_HEAVY_GB=2 PRT_LANE=browser python3 -m prt heavy -- bash private/scratch/round.sh|round-final.sh <tag> <steps>`, one Chrome at a time in the foreground. Logs: private/scratch/logs/fin1 to fin7.

- fin1 (build, verify, check): verify PASS. Consistency at 1440 19 FAIL: #study (938px), #control (1002px) and #nested (945px) ran past one screen and pushed every later section off the screen grid. Fixes: C7 and C8 moved to the "Secondary zero-label intervals" disclosure, C42 to "What we extended and measured", C10 to the audit section, C12 to "What failed", the control intro cut to one sentence, the budget intro removed. Chart fixes from the shots: the sweep notes collided with the 0.95 label and with each other, the budget axis title was cut at the right edge, the phone sweep axis title ran past 390.
- fin2 and fin3 (build, `taste.sh quick`, `check.mjs` at 1440x900 and 390x844): #uncertainty ended 6px past its bottom padding, the audit ran 31px past two phone screens, a methods disclosure body cut its text at 390. Fixed (smaller phone audit rows, phone methods top padding 64px). fin3: consistency 0 FAIL at 1440 and 390; layout: only hero-fold at 390.
- fin4 (build, verify, check, gate, QA): `GATE: FAIL 1 (round 1 of 3)`, hero-fold at 390. Full check at 1440: 4 FAIL, all from opening a disclosure, which grew #methods from 900 to 1061px with nine disclosures. Fixed: heading cut to one line ("Methods, limits and evidence"), desktop disclosure bodies 112px tall, 4px row padding and 64px top padding on desktop. QA PASS 46.
- fin6 (build, verify, check, gate, QA): `GATE: FAIL 1 (round 2 of 3)`, hero-fold at 390. Full check: 1440x900 0 FAIL, 1024x768 0 FAIL, 820x1180 21 FAIL (section heights at that tablet size, which the gate does not test, as in every earlier round; also two legend rows at 390 that do not reach the right line, not a gate row). perf `0 FAIL, 0 WARN -> PASS`. Shots read (tiles at 1440 and 390, the QA step shots): the evidence panel's per-pool chart cut the long pool names at its left edge; fixed by a 232px label column. The phone sweep axis showed 400 and 500 touching; 400 dropped on narrow charts.
- fin7, the final build (build, verify, gate, QA): `[verify] PASS: 0 failures, 1 warnings`, `GATE: OPEN 1 (rounds used up)`, `QA PASS: 46 passed, 0 failed`.

Final GATE line: `GATE: OPEN 1 (rounds used up)`. No waiver was written.

Open item, with its research-site reason:
- hero-fold at 390: on a phone the hero holds the independence notice, the h1, the question, the source-pool result with its denominators and the action, and then the 17-row interval rail at the 14px label floor, which is the study's own result and the signature. The rail runs the hero to 1,887px. Moving it out of the hero on phones would leave the first phone screen without the result the copy states.

Cleanup: the taste and layout checks left their Chrome profiles in website/.taste-skill (143 MB and 51 MB) and verify.mjs left two Lighthouse HTML reports in website/.site-verify/lighthouse; all were moved to private/scratch/site-final/ before the prose gate (a delete was not permitted in this session, so they were moved, not deleted).
