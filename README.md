<p align="center">
  <img src="assets/scruffy-hero.png" alt="Scruffy with a janitorial push broom" width="100%">
</p>

<h1 align="center">Scruffy</h1>

**Scruffy checks whether interface promises hold up when work is delayed, interrupted or fails.**

Use this [Agent Skill](https://agentskills.io/specification) to check one flow.
Does a saved draft survive reload? Can a late reply overwrite a newer result?
Does Cancel protect the work you accepted? Scruffy helps you reproduce the
problem and leave a check you can run again after a fix. Scruffy checks
interface behavior and does not infer AI authorship. It needs no separate model API key.

**[Version 4.1.0](CHANGELOG.md#410--2026-12-12)** adds a single-page probe,
controlled response timing in replay plans and immediate assertions for claims
like “Complete”. See the [maintenance review](REVIEW.md) for known limitations,
token measurements and proposed improvements.

## Try it

From the [checkout](#install-once), start with a disposable example. You need
Python 3, Node, an existing Playwright package and an installed Chromium browser.
Replace `/path/to/node_modules` with the directory containing Playwright.

```sh
python3 scripts/probe.py --target-file evals/state-fixtures/draft-editor.html \
  --tool-root /path/to/node_modules --output /tmp/scruffy-draft --execute
```

The probe edits fields and clicks buttons across the page. It can submit forms.
Use an isolated test app with synthetic data. For a running app, supply the
revision of the **app under test** and a fresh output directory for each run.

```sh
python3 scripts/probe.py --url http://localhost:3000/settings \
  --revision "$(git -C /path/to/app rev-parse HEAD)" \
  --tool-root /path/to/node_modules --output /tmp/scruffy-settings --execute --json
```

Use `--json` for counts and the path to `probe.json`. Omit it for a readable
table. Without `--execute`, the probe only validates arguments.

### Read the evidence

- **Candidate** means a possible issue. Check which action produced the status.
  A “Saved” message can belong to another form.
- **Consistent** covers only the observation window. A late reply can still
  overwrite work after the probe stops watching.
- **Observed** records behavior without a verdict. **Not run** identifies a
  skipped check and its reason.

Open `probe.json` for details. When a candidate has a plan in `plans/`, check
its assumptions before [replaying it](#repeatable-checks). A failed text
comparison alone cannot tell you which search response arrived first.

For a flow the probe cannot reach (a selection, a login, a product-specific
promise), ask the agent:

```text
$scruffy check the report editor at http://localhost:3000.
Verify that the displayed result belongs to the current request, dismissing a
preview preserves accepted work, and failed saves retain a recoverable draft.
Use safe local fixtures and return evidence plus a reusable check. Do not change source.
```

The result is a short table of **passed / failed / blocked / not run**, with
reproduction steps and evidence for failures. A passing result covers only the
named checks. No dashboard, full-site scoring, or eight-category survey is needed.
For repairs, add “Fix verified problems and rerun the same checks.”

## Install once

To try 4.1.0 from the review branch, clone the complete package into a stable location:

```sh
git clone --branch codex/dashboard-review-flow https://github.com/zachary-satterly/scruffy.git
cd scruffy
python3 scripts/doctor.py
```

For Codex, from that checkout:

```sh
mkdir -p ~/.agents/skills
ln -s "$PWD" ~/.agents/skills/scruffy
```

For a Claude personal skill (`/scruffy`):

```sh
mkdir -p ~/.claude/skills
ln -s "$PWD" ~/.claude/skills/scruffy
```

If an entry already exists, inspect it before replacing it. Do not copy only the
nested `skills/scruffy` adapter; it needs the package root. Other agents can read
root `SKILL.md` directly. The skill uses the host's existing browser tools.

Alternatively, install the Claude plugin (choose this or the personal skill):

```text
/plugin marketplace add zachary-satterly/scruffy
/plugin install scruffy@scruffy-marketplace
/scruffy:scruffy check this interface’s state, control and recovery
```

Use `claude --plugin-dir .` to run the local checkout. The marketplace may
serve a different revision until the review branch reaches the default branch.

## Repeatable checks

The optional runner needs Node and an existing Playwright installation; it installs
nothing. Reuse a known dependency with `--tool-root /path/to/node_modules` and an
installed browser with `--channel chrome`. Try a controlled out-of-order response:

```sh
python3 scripts/check_flow.py --plan evals/browser-plans/latest-result.json --target-file examples/async-workbench.html --tool-root /path/to/node_modules --channel chrome --output /tmp/scruffy-latest-result --execute
```

The newer result must remain visible after the older response arrives. The sibling
plans `dismiss-late-result.json` and `preview-recovery.json` exercise dismissal and
failed-request recovery against the same workbench. Use a fresh output directory
for each run; omit `--execute` to validate without operating the fixture.

For a save flow with a deliberately broken and repaired fixture:

```sh
python3 scripts/demo_flow.py --tool-root /path/to/node_modules --channel chrome --output /tmp/scruffy-demo
```

It operates disposable synthetic pages and retains a failure, a repaired pass,
and a recovery pass. This proves the machinery runs; it is not evidence of a
new application bug. No external account is involved.

For a real target, the reviewing agent observes controls and supports expected
behavior using requirements/source. See [proposal format](references/browser-proposals.md).
Compile and validate first:

```sh
python3 scripts/check_flow.py --proposal /absolute/proposal.json --source-root /absolute/evidence --target-file /absolute/app.html --output /absolute/new-check
```

Inspect the plan, then execute or rerun it unchanged after a repair:

```sh
python3 scripts/check_flow.py --compiled /absolute/new-check --target-file /absolute/app.html --tool-root /path/to/node_modules --channel chrome --output /absolute/new-run --execute
```

Use `--url http://localhost:3000/settings --revision <revision>` for a running app.
The runner uses a fresh unauthenticated context, does not reset server data, and
requires a fresh output directory. Authenticated or multi-step flows may need the
host browser or the project's own tests. [Runner details](references/browser-checks.md).

## State, control and recovery

| Promise | Challenge | Healthy explanation to preserve |
| --- | --- | --- |
| This result belongs to the current request | Resolve the newer request before the older one | Explicit history can retain both |
| This progress/status is known | Hold underlying work and inspect its inputs | Honest pending states and labeled estimates |
| Dismiss/correct preserves accepted work | Deliver a late result; correct only one part | Dismissing a view need not cancel remote work |
| Saved work is durable and retryable | Reload; reject a save and retry | Explicitly temporary drafts need not survive |

The working principles are active through [state integrity](references/state-integrity.md),
[human control](references/fluid-interfaces.md) and recovery checks. The
[principle map](references/principle-routing.md) accounts for all 36 library sections
without loading a general audit. It preserves source-confidence limits.

The optional runner now holds and releases same-origin JSON responses in a reviewed
order. Use `--plan` for state/control checks, including a late reply after dismissal:

```sh
python3 scripts/check_flow.py --plan evals/browser-plans/dismiss-late-result.json --target-file examples/async-workbench.html --tool-root /path/to/node_modules --channel chrome --output /tmp/scruffy-control --execute
```

Also try `latest-result.json` and `preview-recovery.json`. These synthetic examples
prove runner behavior, not detection accuracy. [Plan contract](references/browser-checks.md).

- **Automated primitives:** click/type/select/press/reload, exact visible outcomes,
  pending request counts, controlled response order/rejection, and healthy guards.
  Save proposals still compile editable-text persistence and retry scenarios.
- **Project-owned setup:** authentication, database seeding, actual backend failures
  and provider acceptance. Reuse [project fixtures](references/project-fixtures.md).
  Browser response simulation cannot prove remote cancellation or rollback.
- **Without a runtime:** source-supported candidates and exact unrun checks.
- **Other specialties:** general design, prose revision, accessibility, security,
  performance and agent architecture remain separate workflows.

## Cost and stopping rule

One flow, one discovery pass, one verification pass. Load only the applicable
reference; reuse an existing project test when it proves the outcome. No background
audit loops, compulsory reference searches, full report bundle, or design variants.
Instruction size can be measured, but savings require host-reported usage from
isolated equivalent runs. Development usage is not Scruffy usage.

## Existing audit bundles

[Legacy audit protocol](LEGACY_AUDIT.md) preserves schema-2.1 reports, decision
history, approved repair interoperability, and the internal `anti-slop-*` namespace.
Load it only for explicitly requested legacy work. Do not feed a short flow report
to the legacy fix verifier. Existing IDs and decisions remain readable.

<details>
<summary>Legacy taxonomy and modes</summary>

<!-- scruffy-taxonomy:start -->
## The eight slop categories

Scruffy uses four inspection layers to produce findings in eight canonical categories. The layers control review order; the categories classify evidence. Cross-cutting facets prevent category sprawl.

| Category | Durable key | Plain meaning | What turns a suspicion into a finding |
|---|---|---|---|
| **Product slop** | `product` | The app has no clear user, job, outcome, differentiator, or reason to return. | A missing or contradictory product decision blocks understanding, trust, or task success. |
| **Information-architecture slop** | `information_architecture` | People cannot find, understand, address, retrieve, or share the information or state they need. | Navigation, labeling, hierarchy, retrieval, URL, or state evidence shows a realistic task becoming materially harder. |
| **Interaction slop** | `interaction` | Controls, state, feedback, and recovery do not behave as promised. | Operating the real task exposes a wrong action, dead end, lost state, unusable path, or misleading transition. |
| **Accessibility slop** | `accessibility` | Semantics, focus, state, contrast, alternatives, or reflow excludes people from the task. | A named accessibility requirement or functional interaction contract fails with reproducible evidence. |
| **Visual slop** | `visual` | Plausible decoration and interchangeable composition replace hierarchy, information, and product identity. | Rendered evidence shows scanning friction, weakened task priority, lost product character, or misleading visual state. |
| **Editorial slop** | `copy` | Words, claims, labels, information sequence, voice, or provenance are vague, repetitive, incoherent, unsupported, or useless at the moment of action. | Quoted reader-facing material plus surface or task context demonstrates a comprehension, choice, trust, recovery, differentiation, provenance, or voice consequence; sentence-pattern findings also require the sentence-review contract. |
| **Structure slop** | `backend_shape` | Routes, data, state, content, or components are shaped so badly that several features fail together. | Source and runtime evidence connect multiple symptoms or unsafe change cost to one shared implementation cause. |
| **Performance slop** | `performance` | Loading and interaction are slow, unstable, wasteful, or dishonest about waiting. | A runtime trace or repeatable measurement connects delay, instability, or waste to user-visible harm. |

### Product slop

The surface never establishes who it serves, what job it performs, or what success looks like. Common signals include features copied from adjacent products, unshareable multi-state experiences, absent return value, and dead-end terminal states.

### Information-architecture slop

Navigation may expose the wrong structure, labels may conceal the reader's vocabulary, or meaningful application states may have no stable address. Information architecture is separate from backend shape: a poor route or content model can create both, but the user-facing retrieval failure remains independently visible.

### Interaction slop

A contents button opens an unwieldy chip strip, a filter sorts instead of filtering, a media action gives no state feedback, or a visual application has no workable keyboard path. These defects require operation of the interface, not inference from appearance.

### Accessibility slop

Missing landmarks, unnamed controls, invisible focus, low contrast, unannounced state changes, absent alternatives, and layouts that fail under zoom are functional defects. Scruffy identifies specific barriers; it does not claim full conformance from a sample.

### Visual slop

Card soup, excessive type roles, decorative badges, arbitrary gradients, identical radii everywhere, synthetic proof, and interchangeable hero composition are candidate signals. They become findings only when rendered evidence shows weak hierarchy, task friction, misinformation, or lost identity.

### Editorial slop

Editorial review covers content strategy, terminology, microcopy, sentence and passage construction, conceptual coherence, claim support, provenance, information sequence, recovery language, and voice. Scruffy first verifies what readers actually see. Automated sentence signals remain leads; a human must test meaning, purpose, portability, voice, and consequences. Scruffy never classifies authorship.

### Structure slop

Content may be fused to rendering, navigation state may have no address, styles may be copied instead of tokenized, or failures may disappear into empty exception handlers. When several visible problems share one verified structural cause, record that cause once and link its dependent symptoms.

### Performance slop

Slow interaction, unstable layout, delayed primary content, blocking third parties, or dishonest wait states count only when measured at runtime. Source size alone can justify an investigation, not a performance finding.

### Cross-cutting facets

Apply these only where the product exposes the concern: **Trust and content integrity**, **Resilience and recovery**, **Localization and adaptability**, **Agent and AI behavior**, **Privacy and safety UX**, **Input and reference-data fidelity**. They refine a category; they do not replace it.
<!-- scruffy-taxonomy:end -->

<!-- scruffy-modes:start -->
## Legacy audit modes

The default skill checks state, control or recovery in one user flow and returns a concise evidence report. It does not create a schema-2.1 audit bundle. The modes and full artifact contract below apply only to explicit legacy audits or continuation of existing bundles.

| Mode | Use it for | Repository authority |
|---|---|---|
| **AUDIT** | Inspect and report on an existing target without changing its source. | Repository writes forbidden |
| **REDESIGN** | Audit, establish a coherent direction, implement authorized source changes, and verify them. | Explicit source-write authority required |
| **DESIGN** | Create an authorized new interface after establishing the product frame and exploring structural directions. | Explicit source-write authority required |
| **DEMONSTRATE-FIX** | Demonstrate reversible live-page changes without representing them as repository changes. | Repository writes forbidden |

New schema-2.1 reports record requested mode, effective mode, selection basis, explicit-request write authority, performed mutations, live demonstrations, and blind status. Validation fails closed when those facts conflict.
<!-- scruffy-modes:end -->

</details>

## Validation and contribution

```sh
python3 scripts/check.py
claude plugin validate .
```

The default suite uses standard-library Python and Node. Browser cases require an
explicit dependency root; enable them with `SCRUFFY_BROWSER_TOOL_ROOT` and optionally
`SCRUFFY_BROWSER_CHANNEL=chrome`. See [maintainer contract](AGENTS.md),
[implementation plan](PLAN.md), and [changelog](CHANGELOG.md).

Local regression tests do not establish superiority to another skill or user
adoption. Before expanding scope, compare independently collected findings,
accepted fixes, time/usage, and repeat use on real projects.

## Credits

The corpus distills and attributes work from Sergei Chyrkov, DesignCourse, UI Collective, Nielsen Norman Group, Deque Systems, Eleken, Kevin Powell, Tim Gabe, Baymard Institute, Y Combinator Design Review, W3C, web.dev/Chrome, MDN, Refactoring UI, Practical Typography, Edward Tufte, and Jon Yablonski's Laws of UX. Exact provenance is in `principles/SOURCES.md` and `principles/SOURCE_LEDGER.md`. Unavailable founding-source attributions are explicitly retired in the ledger. No source text is reproduced.

## License

MIT; see `LICENSE`. The license covers this repository's text and code. Cited works remain their authors' own.
