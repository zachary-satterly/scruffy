# Compile persistence and recovery checks

The host reviewer observes the application and supplies a structured proposal.
`scripts/compile_browser_check.mjs` checks its references and compiles a bounded
scenario into the existing browser runner's plan. It does not discover controls,
infer requirements, call a model, execute setup or judge whether an expectation is
true. Hashes and matching excerpts bind inputs; they cannot establish authority.

Use this route for an editable text field with observable save feedback. Other
controls, flows without an acknowledgment, and race/cancellation tests still need
a manually authored plan or an explicit unsupported/unresolved outcome. Do not
add a fabricated acknowledgment just to fit the template.

## Host procedure

1. Read the application requirement and relevant producer/consumer source. Establish
   what survives a successful save and what happens after a rejected save.
2. Operate the starting state in a disposable permitted environment. Record exact
   selectors, initial values and feedback in a local observation file. The compiler
   requires a referenced observation excerpt containing each selector.
3. Record a distinct changed value, success acknowledgment and a separate healthy
   control to preserve. Reference the source or requirement that supports the
   expectation. Observation alone is not sufficient justification for a requirement.
4. For failure/retry, use an application-owned test control to reject the next save.
   Record its boundary and supported expected error. Never introduce production
   failure injection or treat a fixture's behavior as a backend guarantee.
5. Compile, inspect the proposed actions, then execute under the existing authority.
   A compiled plan is not an operated check. Capture the actual outcome before making
   any finding or repair decision.

## Proposal format

All fields below are required unless explicitly optional. Unknown fields fail.

- `version`: 1.
- `task`, `principle`, `revision`: nonempty text. Revision names the inspected source;
  it is a reviewer declaration, not proof of a deployed revision.
- `environment`: `setup`, `reset`, `boundary` descriptions. They are not executed.
- `viewport`: integer `width`, `height`, each within the runner's supported range.
- `evidence`: unique `id`, `kind` (`source`, `requirement`, `observation`), relative
  `path`, full-file `sha256`, and an exact nonempty `excerpt`. Files must resolve
  within the explicit source root, including through symlinks; files over 2 MiB fail.
- `controls`: unique `id`, `selector`, and `observed_in` evidence ID. Selectors must
  occur in the cited observation excerpt. All used controls must exist initially.
- `expectation`: `status` (`supported` to compile), `support` (source/requirement IDs),
  `consequence`, and `healthy_behavior`. Unresolved expectations emit no plan.
- `scenario`: `kind` (`persistence` or `failure-recovery`), `field` (control ID),
  `initial`, `value`, `save` (button ID or null for input-triggered saving), `status`
  (feedback control ID), `initial_status`, `saved_status`, and `guards`.
- Each guard: `control`, `check` (`text` or `value`), exact `value`, and `support`
  source/requirement IDs. At least one separate healthy control is required.
- Only failure-recovery adds `failure`: `activate` (test control ID), `error_status`
  and `support`. The control must reject the next save once. The plan checks the
  error, retained draft and guard, then retries using the save button or another
  input event. It verifies acknowledgment and restored value after reload.

Initial and changed field values must differ. Initial, success and failure feedback
must differ. A normal persistence plan asserts the initial state and healthy guard,
changes the field, saves if needed, checks acknowledgment, reloads and checks the
restored field plus the guard. It introduces no arbitrary wait or weakened assertion.

```sh
node scripts/compile_browser_check.mjs --proposal /absolute/proposal.json --source-root /absolute/evidence-root --output /absolute/new-compiled-check
```

A successful compile emits `plan.json`, `basis.json`, and the exact `proposal.json`
in a fresh directory. Basis includes source/evidence hashes, expected behavior and
plan hash. Exit 2 refuses malformed, unresolved, stale or ungrounded input; a partial
filesystem write remains incomplete and must not be reused. Example proposals and
boundary cases are executable in `scripts/test_compile_browser_check.py`.

```sh
node scripts/browser_check.mjs --plan /absolute/new-compiled-check/plan.json --basis /absolute/new-compiled-check/basis.json --target-file /absolute/app.html --tool-root /absolute/node_modules --channel chrome --output /absolute/new-run --execute
```

For a running application use `--url` and `--revision` as documented in
[browser-checks.md](browser-checks.md). Before plan actions, the runner checks that
all declared initial selectors resolve exactly once. Missing/ambiguous controls
produce blocked with no plan actions. This preflight navigates and renders the page;
it does not promise zero page-side effects or pre-resolve future dynamic controls.

`--basis` validates the plan hash and retains the basis with the browser receipt.
It binds the stated expectation to the executed plan, not source truth or the current
target version. The plan can run unchanged on repaired versions; actual target hashes
remain separate in each receipt. Review changes to the application's requirements
before treating an old expectation as still applicable. Legacy hand-authored plans
and runs without a basis remain supported and make no proposal-provenance claim.

Register the basis and browser receipt through existing evidence fields. A failed
assertion remains a candidate until its application consequence is verified. Reuse
the existing fix packet's argv command check and `verify_fixes.py`; passing compilation
must never stand in for passing the executable acceptance check.

## Single entry point

`python3 scripts/check_flow.py --help` combines compilation and runner validation.
With `--proposal`, supply `--source-root`; with `--compiled`, reuse the existing
plan and basis unchanged. Both need a target and fresh `--output`. Without
`--execute`, successful validation returns `status: not_run` and exit 0: this is
CLI validation success, not a browser pass. With execution, exit 0 means passed,
1 means operated failure, and 2 means blocked/unknown. The raw runner intentionally
returns exit 2 for its own dry-run. The wrapper preserves that distinction in its
JSON status while allowing successful compile/validation in scripting workflows.
