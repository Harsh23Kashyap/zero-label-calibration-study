# Study site

A static one-page site for the StratPPI zero-label transfer study: the paper's method and our reproduction, the extension and its result, and an application that compares one held-out system across methods and exports an audit record.

- `build/project_data.py` writes `public/data.json` from `results/extension-run1/` only after every `results/*-validation.json` passed, its input hashes match and the clean rerun matched.
- `build/check_projection.py` compares every field of `dist/data.json` back to `claims.json` and the results.
- `tools/check_export.py <record.json> [data.json]` accepts an exported audit record only when its values, data hash and claim ids match.
- `public/kit/moments/` holds the statement moment from tasteskill 2.5.1 (MIT), unedited.
- `UI-SPEC.md` is the design contract; `palette.json` lists every declared colour pair; `design/tokens/` is the palette tool output.

Commands, from this folder:

```bash
npm ci
npm run build        # projects data.json, then vite build into dist/
npm run check        # projection check
npm run preview      # 127.0.0.1 only
```

`SITE_BASE` sets the base path at build time (default `./`). The page carries `noindex` until it is published.

To check the original dataset while building from a different folder, run
`AQA_RATINGS_CSV=/absolute/path/to/ratings.csv npm run build`. An explicit path must exist,
and its SHA-256 must match the saved validation records. Raw ratings stay outside the source release.
Without this variable the builder checks its historical shared-cache path when present;
if that cache is absent it reports that the raw dataset hash was not rechecked.
