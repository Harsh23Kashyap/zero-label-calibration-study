# UI design contract: StratPPI zero-label transfer study

Written before any markup. The site is a one-page Vite and TypeScript build on the toolkit starter, in /ui Site mode: no single-file infra, the system cursor, fonts self-hosted through @fontsource.

## Audience and job

Readers: William Cohen's group and other people who use prediction-powered inference to put intervals on judge-rated QA scores. They know PPI and stratified PPI and want to see in under a minute what was reproduced, what is new and whether the numbers hold.

The page's one job: show that a judge correction learned on other systems gives a usable interval for a new system with no labels from it, show where it fails, and let a visitor check one held-out system and take the evidence away.

Main action: "Compare held-out systems" (the application section). Second action: "Read the method".

## Token plan, pass 1

Colour, six named values from `python3 $UI/resources/palette.py 748478 --neutral-hue warm` (design/tokens/):

| Name | Light | Dark | Job |
|---|---|---|---|
| Paper | #fcfaf8 | #17130f | page ground |
| Ink | #17130f | #fcfaf8 | text, axis, the truth tick |
| Lichen (accent) | #748478 | #a7b5aa | primary button fill, focus ring, selected row; under 3% of any screen |
| Moss | #5d6b61 | #a7b5aa | links and pressed toggles |
| Per-bin blue | #1f6ea3 | #4d98cc | the stratified interval in every chart |
| Single-number orange | #b4602a | #c97a3e | the unstratified interval in every chart |

Status: a missed interval is marked with the Lucide circle-x icon and the word "missed" in Clay #914841 (dark #efb5ae), never by colour alone. Muted text #4a443e, neutral-700 (dark #d8d3ce, neutral-300), raised from neutral-600 and neutral-400 after the taste check asked for 7:1 on running text.

Type: Big Shoulders Display (variable, OFL) for headings and the large figures, used at 500; Literata (variable, OFL) for text, labels and controls at 400 and 500. Three weights at most on the page: 400, 500, 600 (600 only for the h1).

Layout concept: a statement hero whose headline sits on the left line, with the held-out interval rail running across the wrap under it; every later section is one idea on one or two screens, the text on the left line and its exhibit on the split line at column 7.

```
+--------------------------------------------------------------+
| StratPPI study      Paper  Study  Check  Application  [Compare]|
+--------------------------------------------------------------+
| notice: independent reproduction and extension of StratPPI     |
| H1 (cols 1-9)                                                  |
| lead (cols 1-7)                                                |
| +-----------------------------------+  +--------------------+  |
| | interval rail, 17 rows            |  | finding, control,  |  |
| | name  |----o----|  truth tick     |  | saved example      |  |
| | axis: human attribution rate      |  | [Compare] link     |  |
| +-----------------------------------+  +--------------------+  |
+--------------------------------------------------------------+
| section: the paper (text cols 1-6 | method diagram cols 7-12)  |
| section: zero-label transfer (text | coverage and width chart) |
| section: judge-reranked systems (text | signed error strip)    |
| statement moment (one sentence, word highlight)                |
| section: check before trusting (text | accept-rate figures)    |
| section: application (picker | evidence panel | export)        |
| section: methods, limits, evidence, sources (disclosures)      |
| footer: close + disclosure lines                               |
+--------------------------------------------------------------+
```

Alignment: everything starts on the left line of the 1200px wrap or on the column 7 split line; nothing is centred.

Signature: the held-out interval rail. Seventeen horizontal 95% intervals, one per held-out QA system, each drawn against a vertical ink tick at that system's true human attribution rate. It is the study's own object: the primary result is literally how many ticks fall inside their bars. The one judge-reranked system whose tick falls outside is marked "missed". The rail returns in the application, where the selected row is ringed.

## Critique, pass 2, and the revision

Against the defaults:
- A warm off-white ground with a high-contrast serif and a terracotta accent is AI-default look 1. Revised: the accent is a grey-green lichen, not terracotta, the serif is a screen text face (Literata) rather than a display serif, and the display face is a condensed grotesk.
- A big-number hero with three stat tiles was the first idea for the first screen. That is the default hero. Revised: the first screen shows the rail itself, and the figures sit as one short list beside it.
- Five sections of text left and a chart right would repeat one structure. Revised: the reranked section uses a full-width strip, the statement section has no exhibit, the application is a three-part tool and the methods are disclosures.
- Mono labels and ALL-CAPS eyebrows are template chrome (look 5). None are used: labels are 13px sentence case in Literata; numbers use tabular figures in the body face.
- Identical rounded cards with one soft shadow (look 4): there are no cards with shadows; panels are flat with a 1px line.
- Near-black ground with one acid accent (look 2) and broadsheet hairlines (look 3): the light theme is the default, dark is a selected palette, and there are no rules between sections.

## Design system

| Property | Value |
|---|---|
| Tool | none; plain TypeScript modules on the toolkit site starter |
| Component source | /ui kit `selection/toggle-buttons` (exclusive group, aria-pressed, roving tabindex) adapted for the method and source switches |
| Icons | Lucide through `resources/icon.py svg` (download, play, pause, circle-check, circle-x, rotate-ccw) |
| Fonts | @fontsource-variable/big-shoulders, @fontsource-variable/literata |
| Charts | inline SVG built from data.json; palette checked with the dataviz validator in light and dark |

## Spacing

Only 8, 16, 24, 32, 48, 64, 96. Heading to its content 16 (8 under a small heading); between blocks 32; section top padding 96 at desktop, 64 on a phone; card padding 24; grid gap 24.

## Typography (1.25 scale, base 16)

| Role | Size | Weight | Line height |
|---|---|---|---|
| Body | 16 (18 for the hero lead) | 400 | 1.6 |
| Label | 13 | 500 | 1.3 |
| Small | 14 | 400 | 1.5 |
| H3 | 20 | 500 | 1.25 |
| H2 | 40 (32 phone) | 500 | 1.1 |
| H1 | 64 (40 phone) | 600 | 1.05 |
| Figure | 40 | 500 | 1.0 |

Reading measure capped at 68ch.

## Colour, 60/30/10

Paper 60% (ground), a lifted surface #fffefd and 1px line #e9e5e1 for panels 30%, lichen accent 10% at most. Accent reserved for: the primary button, the focus ring, the selected rail row and the pressed toggle fill. Destructive: none (nothing on the page deletes). Contrast, from design/tokens/contrast.txt and palette.json: body 17.75:1 both themes; muted 6.54 light, 7.42 dark; primary button label 4.68 light, 8.65 dark; focus ring 3.80 light, 8.65 dark.

## Copy

Plain, technical, dry: "we" for the work, the systems by their released names, every number from claims.json with its denominator, no adjectives where a number fits. Headings name their own setting (the paper's setting, the zero-label setting, the check setting), so no claim sits under a heading about another condition.

| Element | Copy |
|---|---|
| Primary action | Compare held-out systems |
| Export | Download the audit record |
| Loading | Loading saved results |
| Error | The saved results could not be loaded. The page reads data.json from the same folder; check the connection and try again. Button: Retry |
| Empty selection | Pick a held-out system to see its interval, its control and its label check. |
| Playback | Step through the systems / Pause / Start again |

## States

- Data: loading (aria-busy on the status line), error with Retry, ready.
- Application: no system chosen (the evidence panel says how to start), a system chosen, a method or source rule switched, export done (a status line names the file).
- Toggles: default, hover, focus-visible, pressed, disabled (while data loads).
- Playback: idle, playing, paused (also on a hidden tab), done; under reduced motion the play button is hidden and the step buttons stay.
- Long names: system names wrap; the rail scrolls inside a labelled region below 390px.

## Motion

The hero enters once (data-enter). One dealt moment: word-highlight on the statement section. Playback is user-started, finite (17 steps), pausable and stops on hidden tabs. Hover: buttons step 1px, rail rows tint. Reduced motion: everything rests.

## References and the decision each informed

1. StratPPI (arXiv:2406.04291), Figure 2: interval widths per method on one axis. Decision: one shared x axis for every interval on the page, so widths compare by eye.
2. Forest plots as used in meta-analysis reports: one row per study, a point and its interval, a reference line. Decision: the rail's row anatomy, with the truth as the per-row reference tick instead of one shared line.
3. tasteskill 2.5.1 GUIDE and layout-v4 (in $UI/site/taste): hero alone on the first screen, equal edges, one dealt moment. Decision: the section rhythm and the left-line alignment.
4. /ui kit toggle-buttons: the switch pattern for methods and source rules.
5. The dataviz skill's validator: the per-bin and single-number colours (both themes pass all five checks).

## Revision after the browser checks (9 Dec)

Two renders of the first screen were read at 1440x900 (`.site-verify/screenshots/home/desktop-light-fold.png`, before and after):
- First: the headline and lead across the wrap, the rail under them on the left and three facts beside it. The rail was cut at the fold and the main button sat at y 843.
- Second, kept: a 12-column split. The notice, h1, lead, one fact sentence and both actions sit in columns 1 to 6, and the rail sits in columns 7 to 12. All 17 rows and the action are on the first screen, and the rail is read beside the question it answers.
- Not done: a third render from the taste deal's dealt hero. Every browser job waited 20 or more minutes in the shared queue, so the time went to the checks the gates need.

Other changes from the checks:
- Every split now uses the same 12-column grid with a 24px gap, so all right columns start on one line (x 732 at 1440).
- `main` holds only sections. The loading and error block is its own section and is removed once the data loads. The footer stays hidden until the data or the error shows, which took the layout shift from 0.68 to 0.
- The h1 now names the category: "StratPPI reproduction: error bars with no new labels".
- Muted text moved to neutral-700 (light) and neutral-300 (dark), so running grey text reaches 7:1.
- The nav link "Study" became "Extension", after the heading of the section it opens. The link of the section on screen is marked.
- Disclosures carry a Lucide chevron that turns when open. Hover answers sit under `(hover: hover) and (pointer: fine)`.
- The statement paragraph has `role="note"`, because the moment's script names its host with aria-label and a plain paragraph may not carry one.

## Revision after round 4 (9 Dec, site stage)

- Row charts (the rail and the accept-rate chart) stack the name above the bar under 520px of width and draw at the rendered width; the decision is that every row of the study's result must show on a phone without sideways scrolling.
- One-screen sections centre their content in the screen. On a phone, sections longer than one screen take exactly two.
- The closing puts its action at the top of its screen and the footer lines at the bottom.
- The method diagram's five bin boxes are labelled Lowest to Highest, with a caption naming them as equal-size NLI-score bins.

## Revision for the fix round (10 Dec, AMENDMENT-2)

The token plan, type, grid and signature stay as above, and the accent claim (#748478) stands. The content changed: claims.json now has 27 claims (C1 to C27) that lead with pool dependence and add the StratPPI audit, the family-blocked rule, the question split and the question-level bootstrap. The killed attempt of this stage (04:25 to 04:53) rebuilt the data projection and the copy before this section was written; this section records the plan it followed and the critique, and the later fixes follow it.

Page plan, one line per section (id, idea, exhibit):
- top: the question, what StratPPI does, and C1's numbers (15 of 15 at 0.149, 14 of 15 at 0.046); the rail stays the exhibit.
- paper: what the paper does and how close we came (C22, C23: partial, Prop. allocation); the method diagram.
- study: pool dependence first (C1, C2, C7); coverage and width as a pair of bar charts on their own scales, never one dual axis, with the 300-label control width as a reference line.
- uncertainty: the cohort is fixed, so counts are descriptive (C3 to C6, C8); a histogram of targets covered per bootstrap resample, one row per pool.
- control: within-system StratPPI at 300 labels (C9 to C12); Post-3 under the two evaluation designs with simultaneous intervals.
- audit: all 19 systems (C13 to C15), framed as a difference in setup (truth against estimand) in its heading; a dot plot with a toggle for the implementation.
- reranked: exploratory (C20); the signed error strip.
- statement: one sentence from C2.
- check: check-then-act (C17 to C19); the accept-rate chart.
- application, methods, closing as before; the application adds the family-blocked pools and the audit row to the record.

Sensitive finding: LOCAL_STATUS.json has sensitive_finding true. The first screen leads with the question and the zero-label result; the audit sits in its own section after the control, under a heading that names the evaluation design, and no heading calls it a failure of the method.

Critique of the new exhibits and the revision:
- Four new charts in a row of text-left, chart-right splits repeat one structure (the risk named in pass 2). Kept, because each split pairs a claim with the figure that shows it, and the statement, application and methods break the run. The two audit charts differ in form (four rows against 19 rows with a toggle).
- A dual-axis chart for coverage and width would be the default. Revised: two small bar charts with their own titles.
- The rail's "both missed" label was cut at the right edge at 1440 in the first render; the rail's right margin went from 96px to 112px.
- The hero sentence had two "without the" contrast frames over copy-lint's budget; it now states the narrowing as its own sentence.

## Revision, fix round resumed (11 Dec)

The token plan, type, grid, accent claim (#748478) and signature stand. Every number in the text comes from the 27 claims in claims.json through `data-claim` (C1 to C27); charts plot data.json, which build/project_data.py writes only from validated results, and the projection check compares it back (27 claims, 17 targets, 19 audit systems).

Taste deal (`taste.sh deal tech product "LLM evaluation statistics"`), and why each part was not taken:
- Hero: `photo` (a full-bleed photograph under the words). The study has no photograph of its subject, and the GUIDE forbids mood stock in its place, so the hero was dealt again for a UI-led page: `centred` (a centred headline over one product window).
- Palette: white-mint-tiles (accent #a1ffcb). A mint accent on white fails 3:1 for UI, it is not the registry-claimed accent, and the owner's calm, earthy rule wins on a free axis. Kept lichen #748478.
- Type: Instrument Serif and Instrument Sans. Kept Big Shoulders and Literata, which are licensed, self-hosted and already carry every chart label.
- Moment: pinned-chapters (a scroll-pinned section). Kept the word-highlight statement moment; a pinned section would hold one claim on screen while the reader scrolls past its numbers.

Two first screens rendered at 1440x900 and read:
- The dealt `centred` hero, as a copy of the built page with the hero centred and the rail fading under it (`.taste-skill/alt-centred-fold.png`): the h1 takes four lines, the hard fact drops out of the first screen and only 4 of the 17 rail rows show above the fold.
- Our split (kept): the question, the finding with its denominator, the control and the action in columns 1 to 6, and all 17 rows of the rail beside them. Reason: the first screen answers the study's question with the whole result in view.

Changes in this round:
- Legend items wrap inside the figure on a phone (the old `nowrap` widened the page to 632px at 390), and the truth swatch is a 16px box with a 2px line so it sits on the legend's edge.
- Methods: a split with the disclosures on the left and a provenance figure on the right (released ratings, sealed protocol and amendments, runs with the separate validator and clean rerun, data.json, the exported record). The disclosures share one `name`, so one is open at a time, and each body is a fixed-height scroll region, so opening one never changes the section's height. On a phone the first opens at load.
- Both flow figures have a phone version drawn at 342 wide, so their 14px labels stay 14px (they rendered at about 9px before).
- The close carries the study's name set across the wrap, between the action row and the legal lines.
- The application heading is now "Compare one held-out system across source pools" and its intro is two sentences, so the section is one screen at 1440.
- The signed-error chart is 480px tall from 560px of width, so the reranked section fills its screen.
- Phone rhythm: sections pad 48 above and 32 below; paper, methods and the application are two screens; the audit chart rows are 28px; the evidence panel is 640px tall so the page does not jump when a system is chosen.
- Running text no longer lists the paper's authors; the notice, the sources list and the footer cite the paper.

## Revision, fix round 2 (11 Dec, AMENDMENT-3)

Written before the markup of this round. The token plan, type pairing, grid, accent claim (#748478) and the signature rail stand; the registry entry is unchanged. The content moved: claims.json now has 33 claims, and AMENDMENT-3 adds a paired nested audit, a switch-by-switch comparison of the two StratPPI implementations and question-level intervals that replace three ranges computed over systems.

Page plan, one line per new or changed section (id, idea, exhibit):
- control: unchanged claims C9 to C12; the design key now names the mismatched design as StratPPI's pool with BayesPPI's truth, never "the paper's design".
- audit: C13 and C14 only; RTR-10 and Post-6 are labelled "benchmark" in the chart; the toggle reads "First implementation" and "Second implementation".
- ladder (new, band ground): C15 and C31; a dot plot of Post-3 coverage on the 5,000 replayed draws, first implementation, each single switch (clip, edges, weights) and the second, one group per design, so the eye sees that the weights switch alone lands on the second implementation.
- nested (new, plain ground): C28 to C30; a paired dot plot of the reference implementation's coverage by score-gap z bin, circle for the subset truth and square for the 1,000-row truth on one line per bin, with a toggle between 83 and 300 labels.
- methods: the third amendment, the post-stratified control, C32 (K = 10) beside C21, C33 in the sources, and the withdrawn names in "What failed".
- application: the evidence panel and the export add the system's nested-audit coverage (reference, both label counts); tools/check_export.py checks the new field.
- nav: "Audit" added before "Check" (six words, the limit); it opens the audit run at #audit.

Sensitive finding: LOCAL_STATUS.json has sensitive_finding true. The first screen still leads with the question and the zero-label result. The control, audit, ladder and nested sections sit after the extension, their headings name the setting (300 labels, Post-3, inside the 1,000 labeled rows), and no heading or line calls the result a failure of StratPPI.

Critique of the new exhibits against the defaults, and the revision:
- Two more text-left, chart-right splits make five in a row from control to nested. Kept, because each split pairs one claim group with the figure that shows it. The four exhibits differ in form: four rows with intervals, 19 rows with a toggle, two grouped ladders of five steps and five paired bins. The grounds alternate (band, plain, band, plain), so the run reads as four screens.
- A bar chart of coverage per switch would be the default for the ladder. Revised: a dot plot on the shared coverage axis with a line from the first implementation to each step, so the size of each switch is the line length and the nominal 0.95 line is in view.
- A grouped bar chart per z bin would be the default for the nested audit. Revised: a dumbbell, one line per bin joining the two truths, because the finding is the gap between them and it grows at both ends of the z range.
- Five-step ladder labels at 14px run long on a phone; under 640px the label sits above its dot, as the other row charts do.

## Revision, final round (12 Dec, AMENDMENT-4 and AMENDMENT-5)

Written before the markup of this round. The token plan, the type pairing, the grid, the registry accent (#748478, `registry-claim` PASS again on 12 Dec; `palette.py 748478 --neutral-hue warm` gives the same contrast report as on 9 Dec), the taste deal of 11 Dec and its re-deal reasons, and the signature rail stand. claims.json now has 44 claims; the framing changed with them, so the page plan changes more than the look.

Framing rules for this build:
- The lead is the source-pool result (C1, C34): 15 of 15 at 0.149 with all 18 sources, 14 of 15 at 0.046 without the two judge-reranked sources. The statement moment says it in one sentence.
- The zero-label interval is a heuristic between-system band (C35). The words "nominal 95%" leave the rail title, the key and every heading; they stay only in the withdrawn list, where we say we withdrew them.
- The Post-3 audit becomes a methods note: its four sections move after the check-then-act, budget and sweep sections, and the first of them says so in its heading (see the critique below).
- The paper section no longer says our baseline was proportional; it reports the AMENDMENT-4 Prop. rerun (C36).
- Withdrawn intervals get their own disclosure, "Withdrawn", in the methods section.

Page plan, one line per section (id, idea, exhibit, ground):
- top: the question, the source-pool result, the action; the rail (band).
- paper: what StratPPI does; our reproduction, C22 and C36; the method diagram (plain).
- study: zero-label transfer by source pool, C1, C34, C35, C7; the pool chart, with C16 and C42 under it (band).
- uncertainty: the count over all 17 and under question resampling, C2, C3, C4, C8, C5; the bootstrap chart (plain).
- reranked: the two judge-reranked systems, C20; the signed-error chart (band).
- statement: the lead in one sentence, the dealt word-highlight moment (plain).
- check: check-then-act, C17, C18, C19; the accept-rate chart (band).
- budget (new): the fallback against within-system StratPPI at the same 76 or 126 labels, C37, C38, C39; a paired dot plot per target, fallback and budget-matched StratPPI with Clopper-Pearson intervals, toggle 50-label check (76 labels) or 100-label check (126 labels) (plain).
- sweep (new): within-system StratPPI coverage from 25 to 500 labels against the matched truth, C40, C41, C44; a coverage-against-labels chart, paper corner and first implementation, pooled over 19 systems, with Clopper-Pearson ticks and the 0.95 line (band).
- control: methods note, the 300-label control, C9, C43, C10, C11; the Post-3 design chart (plain).
- audit: methods note, the control's audit on 19 systems, C13, C14; toggle (band).
- ladder: methods note, the Post-3 factor ladder, C15, C31 (plain).
- nested: methods note, inside the 1,000 labeled rows, C12, C28, C29, C30; toggle (band).
- application: the tool; the evidence panel and the export add the target's budget-matched coverage at 76 and 126 labels (plain).
- methods: disclosures, now with "Withdrawn" (C6 and the FINDINGS list) and the five amendments in the provenance figure (band).

Nav (six words): Paper, Extension, Check, Budget, Audit (to #control, where the methods notes start), Methods.

Critique against the defaults, and the revision:
- A line chart with a shaded band for the sweep is the default (a gradient area under a line). Revised: two series of dots joined by thin lines on a categorical n axis (the grid is uneven, 25 to 500, so equal spacing per grid point, labelled with its n), each dot with a vertical Clopper-Pearson tick, no fill. The 0.95 line is the reference; the paper corner's first point at or above it (126) is marked in words on the chart.
- A grouped bar chart of fallback against StratPPI per target is the default for the budget exhibit. Revised: the same row grammar as the audit chart (name, then two markers on one coverage axis joined by a line, circle for the fallback and square for StratPPI), so the reader already knows how to read it, and the one target where the line runs the other way, Post+auto_ais_reranking at 0.635, stands out by its length. The axis runs from 0.60 so that row is on the chart.
- Two more splits make the run from check to nested seven splits. The exhibits differ in form (accept dots, paired dots per target, a curve over n, four rows, 19 rows, a ladder, five bins) and the grounds alternate, so each reads as its own screen. Kept.
- The methods-note headings start with the same two words four times in a row. That is a device used as a label, so only the first of the four (control) says "methods note" in its heading; the other three name their own setting, and a one-line intro in the control section says the next four sections are a methods note on the control.
