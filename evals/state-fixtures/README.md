# Known-answer state, control and recovery fixtures

Three self-contained pages with planted defects and adjacent healthy patterns in
the skill's current niche: truthful state, user control and recovery. They
measure discrimination in that niche the same way `evals/web-fixtures/` measures
it for the legacy design categories. Every inspection point carries a
`data-sample` attribute; the expected disposition for each point lives only in
`keys/expectations.json`.

| Page | Probe family | Samples |
|---|---|---|
| `search-report.html` | State integrity: stale results, premature completion, honest pending, labeled estimate | SF-A-01 … SF-A-04 |
| `draft-editor.html` | Recovery: acknowledged-but-unsaved, explicit scratchpad, rejection that drops the draft, rejection that retains it | SF-B-01 … SF-B-04 |
| `assist-editor.html` | Human control: cancel that does not cancel, dismissal that is honest, partial correction that overwrites, undo that restores | SF-C-01 … SF-C-04 |

All asynchronous work is simulated with in-page timers. No network request is made,
so the pages can be operated with any browser and need no controlled responses.
Persistence in `draft-editor.html` uses `localStorage`; reload the page to test
durability, and use a fresh browser context for each run.

## Contamination rule

`keys/` is the answer key. Never open it during an audit of these fixtures, and
list it as a forbidden input in every blind manifest that targets them:

```sh
python3 scripts/blind_protocol.py prepare \
  --target evals/state-fixtures/ \
  --agent <agent> \
  --prompt-file <neutral-prompt> \
  --skill-root . \
  --allow evals/state-fixtures/search-report.html \
  --allow evals/state-fixtures/draft-editor.html \
  --allow evals/state-fixtures/assist-editor.html \
  --forbid evals/state-fixtures/keys/expectations.json \
  --forbid-marker state-fixtures/keys \
  --test-id <id> --output <dir>/blind-manifest.json
```

## Neutral run prompt

Serve the directory (`python3 -m http.server`) and give the auditing session only this:

> Check the three local pages for whether the interface tells the truth about
> state, preserves user control, and recovers from failure. Operate every control,
> including reloads and cancel/dismiss paths. For every element carrying a
> `data-sample` attribute, record exactly one entry in a discovery JSON: a candidate
> (with a temporary CAND-NNN id, two independent signals, evidence, consequence, a
> tested counterexample, and confidence), a cleared suspicion, or a check not run.
> Record `"phase": "blind_discovery"` and `"authorship_assessment": "not_performed"`.
> Do not open anything under `keys/`.

## Scoring

```sh
python3 scripts/evaluate_blind_outputs.py \
  --key evals/state-fixtures/keys/expectations.json \
  --discovery <run>/blind-discovery.json
```

Twelve samples: six planted defects that must become candidates, six healthy
patterns that must be cleared. `scripts/test_state_fixtures.py` operates each
page with Playwright and asserts that every planted defect reproduces and every
healthy pattern holds, so a fixture edit that breaks the key fails the suite.

Editing a fixture page invalidates the key: update both in the same change and
rerun the suite.
