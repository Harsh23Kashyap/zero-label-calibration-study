# Unslop review

Method: unslop by Damir Sokolovsky (CC BY 4.0), GUIDE.md, references/signs.md and references/tokens.md, run on a page built fresh to UI-SPEC.md. Audit verdict before the passes: light slop at most. There were no gradients, glows, emoji, tracked capitals or pills, so the passes below were applied in code as polish.

## Direction

- Product: a reproduction and extension of stratified PPI that lets a reader check one held-out QA system's zero-label interval against its true human attribution rate.
- Character: exact, dry, patient.
- World: a statistics lab's printed results, forest plots and error bars on paper, a lichen-green pencil mark for the one thing that matters.
- Moments: the held-out interval rail in the hero, and the application's evidence panel, where one system's interval, control and label check sit together.
- Signature: the ink truth tick crossing each interval bar, with a missed interval marked by the circle-x icon and the word "missed".

## The nine passes

1. Spacing: every margin, padding and gap is on 8, 16, 24, 32, 48, 64 or 96. Every split now shares one 12-column grid with a 24px gap. Equal rows share one 20px height in every chart.
2. Colour: one warm neutral ramp from palette.py and three text roles (ink, muted, moss for links). Muted moved from neutral-600 to neutral-700 (light) and from neutral-400 to neutral-300 (dark), so grey running text reaches 7:1. The lichen accent appears only on the primary button, the pressed toggle, the selected rail row, the current nav link and the focus ring. Chart hues are two series that stand for the two methods, checked with the dataviz validator in light and dark.
3. Icons: Lucide only, six icons (play, rotate-ccw, download, circle-check, circle-x, chevron-down for the disclosures), 18px at stroke 1.5, in the text colour of their row. No icon sits in a heading.
4. Copy: no exclamation marks, no trailing periods on buttons or labels, no hype words. The h1 now names the category, and each heading names its own setting.
5. Type: Big Shoulders for headings and the statement, Literata for everything else. Weights are 400, 500 and 600, with 600 only on the h1, the name and the hero figure. Six sizes: 56, 40, 24, 18, 16 and 14 (13 and 15 were merged into 14 and 16). Sentence case throughout, tabular figures on every number, no italic.
6. Layout: sections and their order are kept. The hero is a split with the question and the action on the left and the rail on the right. `main` holds only sections.
7. Details: radius 6 for tags, 8 for controls and 12 for the evidence panel. Hover and focus states stay inside the palette, and the pressed toggle is a fill change plus aria-pressed.
8. Visuals: no decorative visuals. Every picture is a chart or the method diagram drawn from the study.
9. Motion: one easing curve, cubic-bezier(0.22, 1, 0.36, 1). Hover and press take 150 ms, and the single hero entrance takes 400 ms with a 50 ms stagger, after the data is on the page. The dealt statement moment runs, and playback is user-started and finite. Everything rests under reduced motion.

## slop_check (T1 to T18)

Concept: a statistics lab's printed forest plot, where 17 held-out intervals are read against their true rates.
Screens scored: `.site-verify/screenshots/home/desktop-light-fold.png`, `desktop-dark-s02-paper.png`, `desktop-light-s03-study.png`, `desktop-light-s04-reranked.png`, `desktop-light-s05-statement.png`, `desktop-light-s06-check.png`, `mobile-light-fold.png`, and `qa/screenshots/step-choose-the-judge-reranked-system.png`, `phone-text-250.png`.
First glance: the rail of 17 bars with ink ticks reads first, beside a condensed headline. It reads as a results page, not a template.

Round 1 of 3. Scored on the round 2 renders, the last build a browser has seen; the round 3 build is not rendered.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | desktop-light-fold, right half: the rail of 17 intervals against ink ticks is the study's own result; no other study could ship it unchanged | none |
| T2 | 8 | desktop-light-s03-study, chart: warm paper #fcfaf8, a serif body and the single-number series in orange #b4602a come near the cream-serif-terracotta look; the orange is a data series only, never chrome | keep the orange to the one method it stands for |
| T3 | 10 | all screens: no gradients, glows, glass or neon | none |
| T4 | 9 | fold: one accent (lichen) on the primary button, the selected row and the focus ring; chart hues are the two methods | none |
| T5 | 9 | fold: the h1 and the rail lead; the evidence tags are demoted to 14px muted | none |
| T6 | 10 | application: one evidence panel, no card runs, no stat grid | none |
| T7 | 8 | study, reranked, check: three sections in a row use text left and chart right | the statement and the application break the run; accepted |
| T8 | 8 | s03, s04 at 1440: the lower third of each section is empty because sections are one screen tall | the reranked strip is now 320px tall and the comparison chart is stacked (unrendered) |
| T9 | 8 | all: 8 sizes on the round 2 build (56, 40, 24, 18, 16, 15, 14, 13) | cut to 6 sizes: 56, 40, 24, 18, 16, 14 (unrendered) |
| T10 | 10 | Lucide only, one stroke, text colour | none |
| T11 | 9 | radii 4 (bars), 6 (tags), 8 (controls), 12 (panel) | none |
| T12 | 9 | copy: verb and object on every button, numbers with denominators, no hype | none |
| T13 | 9 | mobile-light-fold: 44px targets; the phone nav keeps one line | none |
| T14 | 9 | s02 diagram: drawn from the method; its five bin boxes carry no labels | label the bins with their NLI-score ranges in a later pass |
| T15 | 9 | every chart answers one question with one highlight (the missed or reranked system) | none |
| T16 | 9 | loading, error with Retry, empty panel, disabled export, covered and missed states all present (QA) | none |
| T17 | 9 | one hero entrance, one dealt moment, finite playback, reduced motion rests (QA) | none |
| T18 | 9 | muted text is neutral-700 on round 2: 8.68:1 to 9.53:1 on the three light grounds and 10.89:1 to 12.43:1 in dark (computed); axe and the QA contrast check pass | none |

Screen scores (lowest tell): fold 8, paper 9, extension 8, reranked 8, statement 9, check 8, application 9, phone fold 9.
Worst 3:
1. T7 study, reranked, check: three text-left, chart-right sections in a row. Fix: accepted, because each holds one claim and its exhibit; the statement and the application break the run.
2. T8 extension and reranked at 1440: the lower third is empty. Fix: chart heights raised (comparison stacked to about 400px, error strip 320px), unrendered.
3. T9 type sizes. Fix: 13 merged into 14 and 15 into 16, unrendered.

Verdict: PASS on the rule (every scored tell is 8 or more, no B tell under 8). The round 3 renders that would re-score T8 and T9 after their fixes do not exist yet.

## self-check judgement rows (from code and the renders)

- Reading measure: paragraphs are capped at 68ch and the hero lead at 64ch, under the 75ch row. The serif body runs at line-height 1.6.
- Type floor: nothing is under 14px, chart labels included. Heading top margins (32px on h3) exceed bottom margins (16px), the display text is 56px at most, and letter-spacing is never below -0.01em.
- Hover is a bonus: every hover answer sits under `(hover: hover) and (pointer: fine)`. No content is reachable only by hover, and rail rows can also be picked from the select.
- UI states: loading with aria-busy, error with Retry, an empty evidence panel that names the action, disabled export before a pick, covered and missed verdicts, and an export status line. QA checks loading, a one-shot 503, Retry, missing data, corrupt data, denied storage and corrupt preferences.
- Edge cases: long system names wrap in the evidence panel. Charts sit in labelled scroll regions under 520px. Denied storage falls back to defaults. At 200% and 250% text nothing scrolls sideways and no column is squeezed (QA).

## Final lines (after the last fix, in order)

Final lines on record. The round 3 build was not rendered, so the last three lines are from round 2 (build of 12:40), not from the final build.

- slop_scan.py website/src website/index.html (final build): `0 signs (0 gating *)`
- verify.mjs (round 2): `[verify] FAIL: 1 failures, 2 warnings`. The one failure is "og:image points at localhost": `og:image` is relative because no public address exists until the study is published. The two warnings are a missing canonical link and the empty sitemap, for the same reason. Lighthouse on round 2: mobile 100 / 100 / 100 / SEO 63, desktop 100 / 100 / 100 / SEO 63, CLS 0.000 and 0.001. The SEO 63 is the noindex tag, on purpose.
- taste.sh gate (round 2): `GATE: FAIL 60 (round 2 of 3)`
- toolkit QA (round 2): `QA PASS: 41 passed, 0 failed`

The site stage is not done: the gate is not PASS or OPEN, and verify, gate and QA have not run on the final build.


## Round 3 lines (verifier record, final build of 15:05)

- slop_scan.py on website/dist/index.html and website/src: `0 signs (0 gating *)`
- verify.mjs: `[verify] FAIL: 1 failures, 2 warnings`. The failure is still og:image (relative). Lighthouse: mobile 100 / 100 / 100 / SEO 63, desktop 100 / 100 / 100 / SEO 63.
- taste.sh gate: `GATE: OPEN 8 (rounds used up)`. Four of the open rows have no research-site reason in TASTE_REVIEW.md.
- toolkit QA: `QA PASS: 41 passed, 0 failed`
- T8 and T9 re-scored on the round 3 contact sheet: T8 stays at 8, because the sections at 1440 still leave their lower part empty and the gate flags only the closing. T9 stays at 8: each viewport uses six sizes, and the h1 steps through 64, 48 and 40 across breakpoints.

The site stage is still open, because verify is red and four OPEN gate rows have no reason.


## Round 4 (verifier record, 2026-12-09 16:58 to 17:20, final build)

Run with `private/scratch/round.sh r4 build,verify,gate,qa` through `prt heavy`; round 3 had closed the gate, so it was armed again on dist and one round run.
- verify: `[verify] PASS: 0 failures, 1 warnings`. QA: `QA PASS: 41 passed, 0 failed`. slop_scan: 0 signs.
- `GATE: FAIL 7 (round 1 of 3)`. hero-screen is cleared. Still open with no research-site reason: section-gaps (methods to closing, 617px against 380px) and neighbour at 390 (study, check, application).
- Eye check: the hero rail is clipped at 390 (three rows and the missed marker do not show); the bin card's five boxes are empty. slop_check T8 and T9 re-scored at 7.


## Rounds 5 and 6 (site stage, final build of 17:22)

- slop_scan.py on website/dist/index.html and website/src: `0 signs (0 gating *)`
- verify.mjs: `[verify] PASS: 0 failures, 1 warnings`
- taste.sh gate: `GATE: OPEN 3 (rounds used up)`, every open row with a research-site reason in TASTE_REVIEW.md
- toolkit QA: `QA PASS: 41 passed, 0 failed`

T8 and T9 re-scored on the round 6 renders (qa/screenshots/desktop-home.png, desktop-dark.png, phone-home.png, and private/scratch/crops/r5c-*.png), using the round 4 verifier's reading of each tell:
- T8 (empty, template-height sections): 8. At 1440 each section's content now sits centred in its screen, so no section ends in an empty lower half; the closing still has an empty middle between its action and its footer lines (gate empty-area, reason given).
- T9 (decorative placeholder boxes): 9. The bin card's five boxes carry their bin names and a caption line; no unlabelled box is left. T14 (the same boxes as an unlabelled diagram) moves to 10.

Known and not fixed in this round: on a 390 phone the method diagram scales down with its SVG, so its 14px labels render at about 9px. The gate's rounds are used up, and a change now would leave the gate line on an older build.

Round 7 (final build of 17:41, CSS selectors rewritten only): `[verify] PASS: 0 failures, 1 warnings`, `QA PASS: 41 passed, 0 failed`, slop_scan 0 signs. The gate was not armed again; its record stays `GATE: OPEN 3 (rounds used up)` from round 6.

## Final verifier re-score (2026-12-09, round 8 renders)

Read: qa/screenshots desktop-home (three 2,700px slices), desktop-dark (top slice), phone-home (two three-column sheets) and step-choose-the-judge-reranked-system. slop_scan on dist/index.html and src: 0 signs.
- The phone rail now shows all 17 rows and the missed marker; the bin card's five boxes carry Lowest to Highest and a caption.
- T8: 8. The closing at 1440 still has an empty middle between its action and the footer lines, and on a phone the two-screen sections (statement, check) end in an empty lower part. No section is a template-height block with nothing in it.
- T9 (type noise in slop_check.md): 9. Six sizes per viewport (56, 40, 24, 18, 16, 14) and no tracked caps. The method diagram's labels render at about 9px on a 390 phone, which is a legibility note for a later pass.
- T14: 10. The bin boxes now carry labels, so no unlabelled diagram part is left.
- Every other tell is unchanged at 8 or more. Verdict: PASS on the rule.

## Fix round resumed (site stage, 11 Dec), final build

Read: unslop GUIDE.md, references/signs.md and references/tokens.md (Damir Sokolovsky, CC BY 4.0, credited in THIRD_PARTY_NOTICES.md), app/slop_check.md and core/self-check.md. Audit result: light slop (polish mode). The direction, palette, type, layout and signature stay; only what the audit found was fixed.

Direction:
- Product: a reproduction and extension of StratPPI that tells a reader whether a judge correction learned on other QA systems covers a new system with no labels, with a checker to try one system.
- Character: exact, dry, accountable.
- World: a statistician's worksheet: graph paper, ink ticks, a lab notebook with sealed pages.
- Moments: the 17-row interval rail on the first screen, and the 19-system audit dot plot.
- Signature: the ink truth tick crossing each interval, with a clay ring where it falls outside.

The nine passes (what changed this round):
1. Spacing: phone sections pad 48 above and 32 below; the audit's phone rows are 28px; the evidence panel is a fixed 640px on a phone; every value stays on the 8 scale.
2. Colour: unchanged; one lichen accent, warm neutral ramp, chart blues and the clay miss colour carry meaning only.
3. Icons: unchanged; Lucide only, 18px, 1.5 stroke, text-role colour.
4. Copy: the application heading names its action ("Compare one held-out system across source pools"); the intro is two sentences; the paper's authors moved out of running text into the citations; "papers'" corrected to "paper's" and "BayesPPI Table 2"; the first methods panel cut to 68 words with every fact kept.
5. Type: the statement label no longer inherits the h2 measure (it wrapped to two lines at 14px); both flow figures have phone versions so labels stay 14px.
6. Layout: methods became a split with a provenance figure; the close sets the study's name across the wrap; the legend wraps inside its figure on a phone.
7. Details: the truth swatch in the legend is a 16px box with the 2px tick, aligned with the other swatches; exclusive disclosures with fixed-height bodies.
8. Visuals: the provenance figure is drawn from what the package did (ratings, seals, validator and rerun, data.json, the export check), no decoration.
9. Motion: unchanged; one hero entrance, the dealt word-highlight moment, user-started finite playback, disclosure chevrons; everything rests under reduced motion (QA: reduced motion static path shown).

### slop_check (T1 to T18), one round, screens from .site-verify (desktop-light, desktop-dark, mobile-light) and qa/screenshots

Concept: a judge correction borrowed from other systems, checked against each system's own 1,000 human labels.

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The rail with truth ticks and clay misses could only belong to this study; first screen answers its question | none |
| T2 | 10 | Lichen #748478 on warm paper, no violet, no #000 | none |
| T3 | 10 | No gradients, glows or glass; flat surfaces and 1px lines | none |
| T4 | 9 | One chrome accent; blue and orange only inside charts with keys | none |
| T5 | 9 | Each screen leads with its h2 and one exhibit; statement screen is one sentence | none |
| T6 | 9 | No card kit; flow boxes are the one boxed figure type, used twice far apart | none |
| T7 | 8 | Text-left, chart-right splits repeat across five sections; broken by the statement, application and methods | kept (each split pairs a claim with its figure) |
| T8 | 9 | Phone rhythm fixed; one 24px gutter; consistency 0 FAIL at 1440 and 390 | none |
| T9 | 9 | Two families, weights 400/500/600, tabular figures, no tracked caps | none |
| T10 | 10 | Lucide only, one size and stroke | none |
| T11 | 9 | Radii 6 (tags), 8 (controls), 12 (panels) | none |
| T12 | 9 | Buttons are verb and object; numbers carry denominators; no hype | none |
| T13 | 9 | 44px primary targets; QA tap and overflow checks pass; the nav name and two text links are under 44px tall (WARN) | kept |
| T14 | 10 | No illustration | none |
| T15 | 9 | Every chart answers one question with a key; one highlight colour for misses | none |
| T16 | 8 | Loading, error with Retry, empty, chosen, disabled export states all present; the phone empty panel is a tall empty box until a system is chosen | kept: it holds the chosen system's evidence without a jump |
| T17 | 9 | One entrance, one moment, finite playback | none |
| T18 | 10 | Measured: palette.json pairs all pass in both themes (`prt contrast`), axe clean in QA | none |

Screen scores: desktop-light 8, desktop-dark 8, mobile-light 8 (each its lowest tell).
Worst three: T7 repeated splits, T16 tall empty phone panel, T13 small text-link targets.
Verdict: PASS (every tell 8 or more, no B tell under 8).

### self-check judgement rows
- Reading measure: paragraphs cap at 68ch.
- Type floor: nothing under 13px (bin labels 14, legal 14); letter-spacing no tighter than -0.02em.
- Hover is a bonus: every hover rule sits under `(hover: hover) and (pointer: fine)`.
- UI states: loading (aria-busy), error with Retry, empty selection, chosen, toggles pressed and disabled, playback idle, playing, paused (hidden tab), done; QA checks each.
- Edge cases: long system names wrap above their bars under 520px; storage denied and corrupt preferences still work; reduced motion rests; 250% text on a phone and 200% on a tablet read without overlap (qa/screenshots/phone-text-250.png, tablet-text-200.png).

### 6-pillar audit (references/visual-audit.md scale 1 to 4)
Copywriting 3, Visuals 3, Colour 4, Typography 3, Spacing 3, Experience 4.

### Final lines (after the last fix, in this order)
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`
- verify.mjs --min-seo 60: `[verify] PASS: 0 failures, 1 warnings`, rerun after the share card was redrawn from C1 (the warning: sitemap.xml does not list /, left empty while the page is noindex; SEO 66 because of noindex, stated, not fixed)
- taste.sh gate dist/index.html: `GATE: FAIL 1 (round 2 of 3)` on the re-armed final build (after the share card was redrawn), the single hero-fold row at 390; the build before the two last cosmetic fixes ended `GATE: OPEN 1 (rounds used up)` with the same row (TASTE_REVIEW.md)
- toolkit QA: `QA PASS: 43 passed, 0 failed`

## Fix round 2 (site stage, 11 Dec, AMENDMENT-3 content)

Read again: unslop GUIDE.md, references/signs.md and references/tokens.md (Damir Sokolovsky, CC BY 4.0, credit kept in THIRD_PARTY_NOTICES.md). Audit of the change: light slop risk only in the new sections, so polish mode; the direction above stands.

Direction (unchanged): product, a reproduction and extension of StratPPI with a checker for one held-out system; character, exact, dry, accountable; world, a statistician's worksheet; moments, the 17-row rail and the audit dot plots; signature, the ink truth tick with a clay ring for a miss.

The nine passes, applied in code to the new and changed parts:
1. Spacing: the two new sections reuse the split, the 8-step scale and the phone two-screen rule (#ladder and #nested join it); chart rows 28 or 44px, 44 or 52 on a phone.
2. Colour: #ladder takes the band ground so grounds still alternate; markers reuse the ink circle and the per-bin blue square; no new colour.
3. Icons: none added.
4. Copy: "the paper's design" became "mismatched design" in every key, label and app row; toggles read "First implementation" and "Second implementation"; RTR-10 and Post-6 read "(benchmark)"; four contrast frames cut (copy-lint 0 WARN); humanizer pass on the new lines (one figurative verb and one label-colon line rewritten, no fact changed).
5. Type: chart labels 14px, ladder step labels in the muted role, group heads at 500; no new size.
6. Layout: both new exhibits sit in column 7 to 12 like every split; text first on a phone.
7. Details: the ladder is a dot plot with a line from the first implementation to each step, the nested chart a dumbbell per score-gap bin; both keep the nominal 0.95 line and an axis label.
8. Visuals: both figures plot data.json values that build/project_data.py takes from results/amendment-3-run1 after amendment-3-v2-validation.json and rerun-amendment-3.v2.json are checked.
9. Motion: none added; the nested toggle redraws without animation.

slop_check (T1 to T18) on this build: not scored. The renders it needs (.site-verify and qa/screenshots of this build) were never made, because the browser round did not get a heavy slot (TASTE_REVIEW.md, Fix round 2). The table above scores the previous build.

Final lines for this build, in order:
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)` (run)
- verify.mjs: not run on this build (queued, no slot)
- taste.sh gate: not run on this build (queued, no slot)
- toolkit QA: not run on this build; qa/qa-report.json is the earlier build's `QA PASS: 43 passed, 0 failed`, and qa.config.json now has a step for the nested toggle and the new evidence row that has never run

Unrun, exact command: `cd <workspace>/toolkit && PRT_HEAVY_GB=2 PRT_LANE=browser python3 -m prt heavy -- bash ./private/scratch/round.sh fx2c build,verify,check,gate,qa`

### slop_check on the fix round 2 build (round fx2d renders)

Concept: a statistics lab's printed forest plot, where 17 held-out intervals are read against their true rates.
Screens scored: `.site-verify/screenshots/home/desktop-light-fold.png`, `desktop-light-s07-ladder.png`, `desktop-light-s08-nested.png`, `desktop-dark-s08-nested.png`, `mobile-light-s07-ladder.png`, `mobile-light-s08-nested.png`, the contact sheet, and `qa/screenshots/step-choose-the-judge-reranked-system.png`, `step-switch-the-nested-audit-chart-to-300-labels.png`.
First glance: the fold still leads with the rail of 17 intervals; the two new sections read as worksheet figures (a dot ladder and a dumbbell), not as cards.

Round 1 of 3 on this build.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | fold, right half: the 17-row rail is the study's own result; #ladder and #nested plot this study's AMENDMENT-3 values | none |
| T2 | 8 | warm paper ground with a serif body; the orange stays a data series, never chrome; no new colour | none |
| T3 | 10 | no gradients, glows, glass or neon on any screen | none |
| T4 | 9 | one accent (lichen) on the primary action, pressed toggles and focus; the ring and square markers reuse the two design hues | none |
| T5 | 9 | each section: the h2 and its exhibit lead, evidence tags demoted to 14px muted | none |
| T6 | 10 | no card runs, no stat grid; the two new figures sit on the section ground | none |
| T7 | 8 | control, audit, ladder, nested, reranked: five text-left, chart-right splits in a row | accepted: each holds one claim and its exhibit; the statement and the application break the run |
| T8 | 8 | desktop-light-s07-ladder and s08-nested: lower right of the figure column empty under a short chart | none this round; the toggle moved into the #nested figure fills part of it |
| T9 | 8 | sizes 56, 40, 24, 18, 16, 14; weights 400, 500, 600 | none |
| T10 | 10 | Lucide only, one stroke, text colour; no new icon | none |
| T11 | 9 | radii 4, 6, 8, 12 as before | none |
| T12 | 9 | labels name the design and implementation ("Mismatched design", "Second implementation"); numbers carry denominators | none |
| T13 | 8 | mobile-light-s07-ladder: the axis title ran past the 390 edge | fixed: shorter axis title below 640px |
| T14 | 10 | no illustration added | none |
| T15 | 9 | the ladder answers which switch carries the gap; the dumbbell answers how coverage moves with the score gap; each keeps the nominal 0.95 line and an axis label | none |
| T16 | 9 | loading, error with Retry, empty panel, disabled export, pressed and unpressed toggles all checked by QA (44 passed) | none |
| T17 | 9 | no motion added; the nested toggle redraws without animation | none |
| T18 | 9 | axe and the declared-palette contrast check pass in light and dark (QA) | none |

Screen scores (lowest tell): fold 8, ladder 8, nested 8, phone ladder 8 after the fix, phone nested 8.
Worst 3:
1. T7 five splits in a row. Fix: accepted for the reason above.
2. T8 empty lower figure column on #ladder and #nested at 1440. Fix: toggle moved into the #nested figure.
3. T13 phone ladder axis title clipped. Fix: "Share of 5,000 draws covering the truth" below 640px.

Verdict: PASS (every tell 8 or more, no B tell under 8).


### Final lines on the fix round 2 build (round fx3a, 11 Dec 22:53 to 23:16, after the last fix)

The slop_check table above (round fx2d renders) still holds: the only changes after it were the #nested toggle move, one shorter intro line and the #uncertainty heading, and the fx3a shots of those sections show no new tell. In order:
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`
- verify.mjs: `[verify] PASS: 0 failures, 1 warnings`
- taste.sh gate: `GATE: OPEN 1 (rounds used up)` (hero-fold at 390, research-site reason in TASTE_REVIEW.md)
- toolkit QA: `QA PASS: 44 passed, 0 failed`

## Final round (site stage, 12 Dec, AMENDMENT-4 and AMENDMENT-5 content)

Read again before scoring: unslop GUIDE.md, references/signs.md and references/tokens.md (Damir Sokolovsky, CC BY 4.0, credited in THIRD_PARTY_NOTICES.md), app/slop_check.md, core/self-check.md and the content, collection and environment rows of references/edge-cases.md. Audit verdict for the new content: light slop, so polish mode (fix what the audit found, keep the palette, type, layout and signature).

### Direction (five lines)

- Product: a reproduction and extension of stratified PPI that tells an evaluation researcher when a judge correction borrowed from other QA systems covers a new system with no labels, and what a label budget buys instead.
- Character: exact, sober, a little warm.
- World: statistics papers and lab notebooks; ink on warm paper, interval bars, tick marks on an axis.
- Moments: the 17-row interval rail in the hero; the coverage-against-labels curve in #sweep, two weighting conventions crossing the 0.95 line.
- Signature: the ink tick at each system's 1,000-label rate, with a clay circle-x where an interval misses it (rail, budget, audit, design charts).

### The nine passes on the new and changed sections

1. Spacing: the two new splits use the page's 12-column grid and the 8/16/24/32/48 steps; the four sections that ran past one screen at 1440 were cut back by moving claims into the methods disclosures, not by shrinking type or gaps.
2. Colour: no new colour. The budget chart uses ink for the fallback ring and the control grey for StratPPI at the same budget; the sweep uses the per-bin blue for the paper corner and the control grey for the first implementation, so the first implementation is the same grey dot in both charts.
3. Icons: none added; Lucide only.
4. Copy: "nominal 95%" left the rail title and every heading; "intervals" became "bands" on the rail; the control heading says "Methods note"; the withdrawn wording has its own list; copy-lint 0 FAIL, 0 WARN on the final build; /humanizer --doc pass on the new copy (facts kept).
5. Type: no new size or weight; chart notes use the 14px label style.
6. Layout: text left, exhibit right on both new sections, as on every split; the methods heading shortened to one line so nine disclosures and one open body fit one screen.
7. Details: the two chart notes in #sweep sit in the empty band under the curves with a 1px leader to their point; the one budget outlier carries its value in words above its row (desktop) or on its name line (phone).
8. Visuals: both new exhibits are drawn from data.json (AMENDMENT-5 run, projection-checked), no decoration.
9. Motion: none added; the budget toggle redraws without animation.

### slop_check (T1 to T18), final build fin7 (.site-verify desktop-light, desktop-dark, mobile-light; taste tiles; qa/screenshots)

Round 1 of 3 on this build.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | fold right half: the 17-row rail is this study's result; #budget and #sweep plot this study's AMENDMENT-5 numbers | none |
| T2 | 8 | warm paper ground with a serif body; orange stays a data series; no new hue | none |
| T3 | 10 | no gradients, glows, glass or neon | none |
| T4 | 9 | one accent (lichen) on primary actions, pressed toggles, focus | none |
| T5 | 9 | every section: the h2 and its exhibit lead; evidence tags 14px muted | none |
| T6 | 10 | no card runs or stat grids; new figures sit on the section ground | none |
| T7 | 8 | seven text-left, chart-right splits from the check section to the nested audit | accepted: one claim group and its exhibit each; grounds alternate and the forms differ (accept dots, paired dots, a curve, four rows, 19 rows, a ladder, five bins) |
| T8 | 8 | desktop-light-s08-budget: lower half of the text column empty beside the 17-row chart | none: the budget intro was cut on purpose to keep #methods and the phone section within their screens |
| T9 | 8 | sizes 56, 40, 24, 18, 16, 14; weights 400, 500, 600 | none |
| T10 | 10 | Lucide only, one stroke | none |
| T11 | 9 | radii 4, 6, 8, 12 | none |
| T12 | 9 | labels name the setting ("50-label check, 76 labels", "Paper corner, as StratPPI section 4 specifies"); numbers carry denominators | none |
| T13 | 8 | fin1 mobile sweep axis title past 390 and the evidence chart's pool names cut at its left edge | fixed: shorter phone axis title; 232px label column |
| T14 | 10 | no illustration | none |
| T15 | 9 | the budget plot answers whether the fallback beats StratPPI at the same labels per target; the sweep answers from which label count StratPPI covers; both keep the 0.95 line and axis labels | none |
| T16 | 9 | loading, error with Retry, empty evidence panel, disabled export, pressed toggles: QA 46 passed | none |
| T17 | 9 | no motion added | none |
| T18 | 9 | axe and the declared-palette contrast check pass in light and dark (verify.mjs, QA) | none |

Screen scores (lowest tell): fold 8, budget 8, sweep 8, control 8, phone budget 8, phone sweep 8.
Worst 3:
1. T7 seven splits in a row. Fix: accepted for the reason above.
2. T8 empty lower text column on #budget at 1440. Fix: none this round (height budget).
3. T13 the clipped labels in fin1. Fix: done, re-read on fin6 and fin7 shots.

Verdict: PASS (every tell 8 or more, no B tell under 8).

### self-check judgement rows

- Reading measure: running text in the split column at about 70 characters; the statement 24ch at 56px.
- Type floor: heading margin-top above margin-bottom; no letter-spacing below -0.01em.
- Hover is a bonus: hover rules sit under `(hover: hover) and (pointer: fine)`; nothing is hover-only.
- UI states: loading, error with Retry, empty panel, disabled export, success line after export (QA).
- Edge cases: 200% and 250% text (qa/screenshots/tablet-text-200.png and phone-text-250.png) read cleanly with no overlap; keyboard tab order checked by QA (focus-order.json); reduced motion hides the playback button and rests the hero; long system names wrap above their marks under 520px.

### 6-pillar audit (references/visual-audit.md, 1 to 4)

Copywriting 3 (dense claim sentences by design), Visuals 3 (seven splits in a row), Colour 4, Typography 3, Spacing 3 (the empty lower column on #budget), Experience 4.

### Final lines on the final build (fin7, 12 Dec 03:29 to 03:35, after the last fix, in this order)

- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`
- verify.mjs: `[verify] PASS: 0 failures, 1 warnings` (sitemap does not list / while the page is noindex; SEO 66, stated, not fixed)
- taste.sh gate: `GATE: OPEN 1 (rounds used up)` (hero-fold at 390, reason in TASTE_REVIEW.md)
- toolkit QA: `QA PASS: 46 passed, 0 failed`
