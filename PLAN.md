# Implementation plan: dependable checks and verified repairs

## Objective

Make Scruffy translate applicable review principles into application-specific checks,
execute those checks, and leave useful repairs with repeatable acceptance tests.
Measure its contribution against ordinary review of the same application version.

This file is the single implementation plan. Change the work-package status here;
do not create parallel work-order documents, completion percentages, dated reports,
or adoption trackers. Executable cases and Git diffs carry implementation evidence.
Raw application evidence stays outside the public package and is retained only as
needed to reproduce an unresolved issue or verify a claimed result.

## Current implementation and boundaries

Already available: static leads, operated-check instructions, capability discovery,
a browser JSON-plan runner, evidence receipts, scoped repair decisions, verification,
repeat-audit continuity, and a comparison coordinator. These remain the foundation.

Implemented first slice: `compile_browser_check.mjs` validates source/requirement
references and observed control bindings, then compiles text-field persistence and
one-shot failed-save/retry checks. The browser runner validates initial selector
uniqueness and binds the proposal basis to its execution receipt. The same compiled
check is exercised through the existing approved-fix verifier on a disposable copy
of Scruffy's actual dashboard, with a deliberate storage-write removal, restoration,
and reintroduction. This is regression proof, not a newly discovered application bug.

Still missing: broader flow support, explicit coverage of skipped applicable checks,
and an engineering comparison of discovery and verified repairs without confusing
owner judgments with independent human research. Controls without save feedback
are outside this compiler's current templates; no acknowledgment should be invented
to make another application fit.

Do not replace these tools with a new framework or host an additional service.
Preserve Python-only use, optional browser dependencies, existing audit schema and
repair interoperability. New planning data belongs in a separate versioned plan
artifact unless a demonstrated compatibility need justifies a canonical change.

## Work packages

### 1. Bind a check to the application's behavior

Status: implemented for the initial text-field persistence/recovery slice. Broader
cancellation, duplicate activation and stale-result checks remain planned.

- Inspect the actual source, rendered controls, supplied requirements and producer/
  consumer boundary. Identify the authoritative save or submission behavior.
- Represent the task, source revision, applicable principle, observed locator,
  setup/reset procedure, expected result, supporting source, and healthy exception.
- Record unsupported expectations explicitly. A plausible assumption cannot become
  an assertion merely because it produces a failing test.
- Start with persistence and recovery: acknowledged saves, immediate navigation,
  failed saves, retry, cancellation, duplicate activation and stale results. Select
  only the cases relevant to the particular application.

Owners: `references/state-integrity.md`, `schema/rules/baseline-operated.json`,
`references/browser-checks.md`; add only the planning contract and validator needed
for the executable handoff. Read root SKILL before changing runtime instructions.

Acceptance: a fresh reviewer can locate the basis of each expected result, distinguish
an acknowledged save from a pending write, and identify the legitimate case that
must remain working. Unknown requirements remain unresolved. No application names,
private source copies or target answer keys enter the public method.

### 2. Produce a runnable plan from observed controls

Status: implemented for the initial slice, including input-triggered autosave,
explicit save, one-shot failure/retry, initial control preflight and receipt binding.
Arbitrary flow generation and automatic requirement inference are not implemented.

- Let the host agent propose actions and assertions from the observed application;
  use deterministic code to validate and compile the proposal into the existing
  browser-plan format. Do not add an embedded model provider or credential flow.
- Resolve selectors against the target before execution. Reject missing or ambiguous
  targets; prefer accessible roles/names or existing stable test identifiers.
- Validate assertion provenance, supported actions and target binding. Do not guess
  selectors, silently alter expected values or add waits merely to obtain a pass.
- Handle setup and cleanup through explicit, reviewed application-owned fixtures.
  Fresh browser state does not imply reset server state.
- Add runner operations only when a required case cannot be represented with the
  existing contract. No arbitrary page-code execution or automatic test healing.

Owners: `scripts/browser_check.mjs`, its tests and browser-plan fixtures; a small
proposal validator/compiler if needed. Use existing doctor tool discovery.

Acceptance: a proposed plan runs against an observed application flow; unknown
controls and unsupported assertions fail before execution. The same compiled plan
and assertions survive the original failure, repair and reintroduction. Dynamic
race/retry cases use an explicit test boundary, not production disruption.

### 3. Make performed coverage and omissions visible

Status: partial. Executed plans retain passed/failed/blocked receipts and provenance;
compilation is explicitly unexecuted. Coverage of all applicable checks and visible
unresolved expectations remain planned.

- Assign every applicable check an explicit outcome: passed, failed, blocked,
  not run or unresolved expectation; keep not-applicable checks reasoned separately.
- A failed check is a candidate, not automatically a finding. Inspect the evidence,
  application contract and user consequence before admitting it.
- Connect each result to the existing receipt and evidence path. Ensure summaries
  do not turn a started run, missing record or fixture failure into success.
- Reuse the existing task/coverage display. Show necessary next actions alongside
  a blocked check; avoid another dashboard, decorative progress or duplicate logs.

Owners: `references/browser-observation.md`, `scripts/browser_observation.js`,
`references/output-schema.md`, `scripts/render_dashboard.py`, and existing validators.

Acceptance: an audit cannot claim a persistence or recovery check was performed when
only its instructions were generated. The reviewer can identify what ran, what
happened and what remains unknown from the existing report.

### 4. Carry useful findings through repair

Status: integration verified on disposable dashboard regression cases through the
existing approved-fix verifier. Application-owned repairs and acceptance-test
installation for newly discovered findings remain planned.

- Bind a verified candidate to a scoped fix packet and an existing approval decision.
- Run the original check before and after an authorized repair. Preserve its expected
  result and include a neighboring healthy behavior.
- Put the reusable regression in the application's own tests under its write
  authority. Keep private locators, data and fixture setup out of Scruffy's defaults.
- Verify deliberate reintroduction only in a disposable copy. Never modify the live
  application merely to demonstrate detection.

Owners: `scripts/verify_fixes.py`, existing fix-loop references and the repair
runtime's consumer contract. Read `mop/AGENTS.md` before modifying its implementation.

Acceptance: a failure is reproduced, the approved repair passes the unchanged test,
a healthy case remains passing, and reintroduction is caught. Decisions and notes
survive the handoff; failed/manual/unexecuted checks retain their actual status.

### 5. Diagnose contribution on the existing application portfolio

Status: portfolio comparison remains planned. A fresh neutral reviewer independently
compiled and ran a separate synthetic application, then caught a removed storage
write with the unchanged plan. This verifies transfer of the documented procedure;
it is not a portfolio comparison or an independent human usability session.

Use the existing content editor, vault-backed operations dashboard, investing
dashboard and photo-participation application. Verify current paths, revisions,
test boundaries and permission before operating them. These applications supply
product context; isolated fixtures prove only the behavior their contracts expose.

- Reproduce relevant cases from application source and retained tests. Old narrative
  claims without available raw evidence are leads, not recovered comparison results.
- Give ordinary review and Scruffy the same task, source snapshot, tools, model
  settings and declared limits. Keep sessions and outputs separate; record actual
  isolation limits and unavailable runtime measurements.
- Classify each difference as coverage, observation, understanding, judgment or
  execution failure. Correct the narrow owner rather than expanding instructions
  indiscriminately.
- Compare supported consequential defects, unsupported recommendations, duplicates,
  exercised states, owner interventions and verified repairs. Count shared causes
  once. Keep healthy no-finding outcomes and failed runs visible.
- Use owner adjudication for engineering decisions. Do not manufacture independent
  reviewer identities or relax the existing independent-study result requirements.
  If the coordinator needs owner-mode support, add an explicitly labeled engineering
  result type with separate reporting; do not relabel it as completed human research.
- After a capability change, forward-test on another applicable flow without giving
  the reviewer the diagnosis or expected answer. Development cases are not holdouts.

Owners: `scripts/comparison_study.py`, its tests, `references/comparison-study.md`,
existing evaluation tools and application-owned regression tests.

Acceptance: each asserted contribution identifies the task, evidence, comparison
condition and observed outcome. Repeated runs show whether it recurs. Mixed or
negative results produce a specific repair or scope decision; no aggregate win is
inferred from report length, finding count or passing internal tests.

### 6. Keep the useful scope and remove redundant machinery

Status: ongoing. Keep the existing runner, verifier, audit schema and optional
browser dependency model. The broad README roadmap has been replaced with this
single plan; no parallel work-order or adoption trackers are being added.

- Keep additions that close demonstrated misses without creating unsupported findings
  or unnecessary owner correction. Remove additions that duplicate existing checks
  or add effort without improving coverage, decisions or verified repair.
- Retain source provenance, healthy controls, compatibility tests and required runtime
  references. Lack of imports alone does not establish that a CLI entrypoint or
  progressively loaded skill reference is unused.
- Remove obsolete code only after checking entrypoints, documentation, imports,
  fixtures and callers; replace or delete its tests in the same scoped change.
- Run the full suite, optional real-browser cases when affected, both plugin
  validators, and the maintainer-required neutral forward test for behavior changes.
- Update this plan in place. Remove it when completed; preserve lasting behavior in
  runtime documentation, tests and the changelog rather than a permanent job ledger.

Acceptance: Scruffy's documentation describes demonstrated capabilities; application
regressions remain runnable; unsupported capability and superiority claims are absent.
The implementation can be explained through code and a repair demonstration without
relying on a stack of job reports.

## What completion means

The engineering objective is met when applicable principles produce executed,
application-grounded checks; useful findings become correctly scoped verified
repairs; and comparison evidence identifies Scruffy's contribution and its costs.
No numerical uplift is promised in advance. A repeated failure to add value calls
for simplifying or narrowing the method, not redefining success after the run.
Independent usability, regular screen-reader-user acceptance, adoption and public
superiority claims remain separate questions. They do not block owner-led engineering
work, and this plan does not label them complete.
