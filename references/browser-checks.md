# Persistent browser checks

`scripts/browser_check.mjs` executes a reviewed JSON plan with explicitly supplied
Playwright dependencies. It is optional: Python-only installation and audit flows
still work. It does not create findings, run axe, certify accessibility or generate
a test from prose. The [proposal compiler](browser-proposals.md) can compile
reviewer-grounded persistence and recovery scenarios. The plan is the permanent regression, committed beside the
project's own tests when authorized.

## Run a reviewed plan

From the Scruffy source root:

```sh
node scripts/browser_check.mjs --plan evals/browser-plans/dashboard-context.json --target-file /absolute/path/dashboard.html --tool-root /absolute/path/node_modules --channel chrome --output /absolute/path/new-evidence-directory --execute
```

Omit `--execute` to validate the plan without importing packages, launching a
browser or writing output. Supply an existing trusted Playwright package in an
explicit project or node_modules directory. `--channel chrome` reuses installed
Chrome; omission uses Playwright's bundled Chromium. No dependency, configuration,
browser profile or browser binary is installed or copied automatically.

`--target-file` serves one self-contained HTML file on an owned loopback server
and records its byte hash. It cannot serve a project asset directory. For a
running application use `--url http://127.0.0.1:PORT/ --revision SOURCE-REVISION`
instead. URL revisions are explicitly caller supplied, not proof of a deployment's
source. Avoid credentials or sensitive data in plans; traces and screenshots can
contain page content. Execution uses a fresh context, not your authenticated
browser. It does not reset server state or form a security/network sandbox.

The output directory must not exist. Receipts are atomically published before
setup and after each step. A blocked receipt names the stage and a remedy; for
dependency, launch and navigation failures it also keeps the first line of the
underlying error as `detail` (for example the missing Chromium executable path),
so a Playwright/browser version mismatch is diagnosable from the receipt alone. The run records plan/runner hashes, local target hash
or asserted URL revision, browser/package/runtime versions, profile, individual
step outcomes and hashed screenshots/trace. A failed outcome assertion retains its
expected and last observed value (strings truncated at 240 characters, with an
explicit flag). These values are local test evidence; use disposable test data. A copy of the exact plan is retained.
Only HTTP requests to the target origin are allowed; blocked requests are counted
and prevent a clean pass. WebSocket and browser-internal traffic are not a claimed
network boundary. Service workers and popup pages are disabled. Limited console
levels and response status/path metadata are recorded; no headers, bodies, query
strings or console text enter the receipt. The trace can contain more detail.

## Plan contract

Version 1 requires `name`, `viewport` (width/height), `reducedMotion` (`reduce` or
`no-preference`) and a nonempty `steps` list with at least one `expect`. Optional
`fragment` opens a deep link. Optional `preflight` lists unique initial selectors
that must each resolve exactly once before plan actions; a mismatch is blocked. Each step has exactly the supported fields:

- `click`: selector, optional position `{x:25,y:75}` in integer percentages 0-99.
- `fill`, `press`, `select`: selector and string value.
- `reload`: no additional fields.
- `wait`: ms, at most 3000, for a documented timing condition, never to hide failure.
- `expect`: selector and check; `visible`, `hidden`, `focused`, `enabled`, `disabled`; or `text`, `value`,
  `attribute` with an exact string value (attribute also requires its name); or
  `count` with an integer value. Text comparison trims outer whitespace only.
  An assertion polls for up to five seconds until the expected state appears, so it
  proves that a state is eventually reached, not that it holds now. Add
  `"immediate": true` to observe once, without waiting: use it right after a
  polled assertion has established a claim (for example, status reads “complete”)
  to check whether the promised artifact already exists at that moment. A polled
  assertion cannot detect a premature success claim; an immediate one can.
- `hold_response`: id, path, method. Hold fetch/XHR replies for an exact path on the
  target origin, after this step. Unique id, no query/wildcard/host; GET/POST/PUT/
  PATCH/DELETE. Matching requests do not reach the server. At most eight gates and
  eight requests per gate; unrelated methods fall through.
- `expect_held`: id and count (1–8). Wait for exactly that many intercepted requests
  so a missing or duplicate activation cannot silently pass.
- `fulfill_response`: id, zero-based request index, HTTP status and body (a JSON
  string). Release that request once; indices retain arrival order. Responses are
  `application/json`; there are no credentials, header overrides or executable
  response scripts. Receipt metadata records counts/order, not request bodies.

These gates require a disposable app-owned test target. They simulate responses;
they do not prove backend completion, rollback or remote cancellation. The plan
must still include a visible outcome assertion, not just an intercepted request.
Wait for an app-owned settled marker/event before asserting a late reply had no
effect. A fixed sleep or immediate screenshot can miss the callback. Outstanding
requests may be intentional when checking a pending state; the receipt records
which replies were fulfilled and browser shutdown aborts those still held.

Try a bounded state/control/recovery check without authoring a harness:

```sh
python3 scripts/check_flow.py --plan evals/browser-plans/latest-result.json --target-file examples/async-workbench.html --tool-root /path/to/node_modules --channel chrome --output /absolute/new-run --execute
```

`dismiss-late-result.json` and `preview-recovery.json` operate the same disposable
workbench. These are public demonstrations, not hidden accuracy benchmarks. Adapt
selectors and expected outcomes from the inspected target contract; fixture values
are not universal app requirements. Reuse the unchanged plan after a repair.

Playwright CSS locators are strict for single-element operations. Unknown steps,
fields, assertion types and plans without outcome checks are refused. There is no
arbitrary evaluation, skip, assertion healing or retry option. Each check runs
once; assertions poll for up to five seconds. A plan is limited to 100 steps and
120 seconds overall. A stalled process may need the existing verifier's process
budget; do not interpret a durable `started` receipt as completion after a crash.

Exit 0 means every step passed and evidence capture completed. Exit 1 means an
operated step failed. Exit 2 means validation refusal, not run, setup blocked or
unknown completion. Read the receipt for the distinction. A passing check only
establishes its declared outcome, not whole-page correctness or usable performance.

Optional `--basis /path/basis.json` binds a compiled proposal basis to the exact
plan hash and retains it in the run artifacts. A mismatch is refused before setup.

## Repair integration

Use a `command` acceptance check in the existing fix packet, with argv beginning
with Node and this script, followed by the reviewed paths and `--execute`. Set
`expect.exit_code` to 0 and run `verify_fixes.py --execute` as usual. Supply a fresh
output directory for every invocation. Do not remap exit 1 or 2 to success, import
an old pass, or weaken an expected value to make a repair pass. Register the
receipt and trace through existing typed evidence; no audit schema changes are
required.

Keep the plan unchanged across original, repaired and deliberately reintroduced
versions. Compare its hash in all receipts. Record the target hashes and preserve
the failing attempts. For real projects, put fixture setup and cleanup under the
project's own test ownership; this runner does not silently execute other projects'
configuration or manage their databases.

## Maintainer checks

`python3 scripts/test_browser_check.py` runs dependency-free CLI/receipt tests with
Node, explicitly skipping browser integration if its dependency root is absent.
To execute the actual browser cases, set `SCRUFFY_BROWSER_TOOL_ROOT` and optionally
`SCRUFFY_BROWSER_CHANNEL=chrome` before running that test script. It checks a
failure/repair/reintroduction sequence and generated dashboard navigation/feedback.

Generate the public dashboard fixture with
`python3 evals/browser-plans/build_dashboard_fixture.py /absolute/new/fixture`.
Its image is explicitly synthetic; it proves location-selection behavior, not an
application finding. Persistent plans live in `evals/browser-plans/`.
