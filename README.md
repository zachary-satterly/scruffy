<p align="center">
  <img src="assets/scruffy-hero.png" alt="Scruffy sweeping a field of cartoon nuts and bolts with a janitorial push broom" width="100%">
</p>

<h1 align="center">Scruffy</h1>

<p align="center">
  <a href="https://github.com/zachary-satterly/scruffy/actions/workflows/validate.yml"><img src="https://github.com/zachary-satterly/scruffy/actions/workflows/validate.yml/badge.svg" alt="Validation"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-7a4f8f" alt="MIT license"></a>
</p>

Scruffy finds AI slop in web apps. It is an [Agent Skill](https://agentskills.io/specification) for Claude Code, Codex, and any other agent that can read a `SKILL.md`. Point it at a URL, a screenshot, a prototype, or a repository. With browser access, it operates the interface; with source access, it inspects the implementation. It returns findings with evidence, severity, confidence, and an acceptance check, and identifies what it could not test.

**What “AI slop” means here:** app output that looks finished because a generator, template, or builder supplied a plausible surface while the product decisions underneath were skipped. Scruffy checks eight categories: product, information architecture, interaction, accessibility, visual, editorial, structure, and performance.

**What it does not mean:** Scruffy does not guess whether AI wrote the app. It judges the result, not the author. The same failures show up in hand-written, templated, outsourced, and generated work. No sentence statistic in this repository becomes an authorship score.

## Install

### Claude Code

The repository is a Claude Code plugin and its own one-plugin marketplace.

```text
/plugin marketplace add zachary-satterly/scruffy
/plugin install scruffy@scruffy-marketplace
```

Then:

```text
/scruffy:scruffy audit https://example.com end to end. Operate the real tasks, capture desktop and mobile evidence, and show me the cleared suspicions too.
```

If you want the bare `/scruffy` command instead, install the checkout as a personal skill:

```sh
git clone https://github.com/zachary-satterly/scruffy.git
mkdir -p ~/.claude/skills
ln -s "$(pwd)/scruffy" ~/.claude/skills/scruffy
```

For a private fork, authenticate Git first; Claude Code uses your existing credential helpers. See the [private-marketplace docs](https://code.claude.com/docs/en/plugin-marketplaces#private-repositories).

### Codex

```sh
git clone https://github.com/zachary-satterly/scruffy.git
mkdir -p ~/.agents/skills
ln -s "$(pwd)/scruffy" ~/.agents/skills/scruffy
```

```text
$scruffy audit https://example.com and prioritize the structural fixes
```

Use `.agents/skills/scruffy` inside a project to install for that repository only. Codex may also pick the skill up implicitly when a request matches the `SKILL.md` description.

### Other agents

Point the agent at the root `SKILL.md`. Claude Code and Codex load that same file; `.claude-plugin/` and `agents/openai.yaml` hold distribution metadata only, and `skills/scruffy/SKILL.md` is a generated adapter that delegates to the root. An agent without a live browser or file access falls back to static analysis and marks every runtime check as not run.

## Check your installation

```sh
python3 scripts/doctor.py
```

The diagnostic checks package files, metadata, Python, optional test/host commands,
and reports what remains unverified. It does not launch a browser or inspect
credentials. Use `--json` for a machine-readable result and `--output-dir <path>`
to inspect an output destination without creating it.

Existing browser tooling can be reused without installing another stack. Pass a
known project or `node_modules` directory to `python3 scripts/doctor.py --tool-root
/path/to/project --json` (repeat the flag for more roots). This reads package
metadata only; an actual browser/tool probe is still required. The
[state-integrity module](references/state-integrity.md) adds paired checks for
submitted drafts, pending work, eligibility and missing-data claims.

For live rendered evidence, the optional [browser collector](references/browser-observation.md)
runs through your agent’s existing page-evaluation capability. It records visible
controls, text styles, geometry and local timing samples without reading form values
or browser storage. Task operation and screenshots remain explicit host steps.

For repeatable browser regressions, use the optional [Playwright plan runner](references/browser-checks.md).
It reuses an explicitly supplied dependency, preserves screenshots and traces, and
fails when a declared outcome is not observed. Saved plans can run as command
acceptance checks through the existing fix verifier. No browser installation is
performed automatically.

## Upgrade to 4.0.0

This release changes command execution defaults. Legacy shell checks need
`--allow-shell` in addition to `--execute`; otherwise they remain `not_run`.
Prefer `argv` arrays. Commands inherit fewer environment variables; pass any
additional required variable explicitly with `--env-allow NAME`. New receipts
omit raw command output and command text. Existing audit artifacts and legacy
receipts remain readable. See the [release notes](CHANGELOG.md#400--2026-09-04).

For a Claude Code plugin installation, update it and restart Claude Code:

```sh
claude plugin update scruffy@scruffy-marketplace
```

For a Git checkout linked as a personal skill, run this from the checkout after
preserving any local edits, then restart the agent:

```sh
git pull --ff-only
```

## How an audit runs

Scruffy follows five stages using the capabilities available in the host agent. Unavailable observations stay explicitly unverified.

1. **Frame.** Record the product, its audience, the task under test, constraints, and which of the nine capabilities (browser, source, screenshots, traces, write access, and so on) are actually available. A missing capability is disclosed; it is never counted as a defect and never papered over with invented proof.
2. **Ground.** Load the cited [principle corpus](principles/PRINCIPLES.md), any taste evidence the user supplied, and, if a design-reference connector such as Mobbin MCP is connected, shipped-product references for the pattern in question. A popular pattern is evidence of convention, not of quality.
3. **Audit.** Operate representative tasks rather than judging screenshots. Run the deterministic [rule packs](references/rule-packs.md) against page HTML to raise leads. Every lead is then confirmed or cleared by operating the interface; cleared suspicions are published beside confirmed findings. A finding needs evidence, a demonstrated user consequence, and a falsification attempt. Category gates are enforced by the validator: performance needs a runtime measurement, accessibility a named criterion and a receipt, visual a rendered receipt, interaction an operation receipt, and critical severity needs high confidence and two receipts.
4. **Repair.** Only human-approved items, only with explicit source-write authority. Design work gets three rule-cited directions per work group, each anchored to a reference image; the human picks one.
5. **Verify.** Re-run the acceptance checks and reconcile every stable finding ID. Code having changed is not the same as a finding being fixed: where the audit attached an executable fix packet, `verification.json` has to show its checks passing before the next revision may call the item fixed.

Repeat audits use an immutable registry. Each earlier item must be carried, reopened, fixed, cleared, merged, or superseded; a shortlist can shrink, the record cannot. Blind audits quarantine prior reports, freeze discovery by hash, and reveal the baseline only during reconciliation. Target content (copy, DOM attributes, comments, payloads) is treated as untrusted data, so a page that tells the auditor to change scope gets recorded as evidence and otherwise ignored.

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
## Modes

| Mode | Use it for | Repository authority |
|---|---|---|
| **AUDIT** | Inspect and report on an existing target without changing its source. | Repository writes forbidden |
| **REDESIGN** | Audit, establish a coherent direction, implement authorized source changes, and verify them. | Explicit source-write authority required |
| **DESIGN** | Create an authorized new interface after establishing the product frame and exploring structural directions. | Explicit source-write authority required |
| **DEMONSTRATE-FIX** | Demonstrate reversible live-page changes without representing them as repository changes. | Repository writes forbidden |

New schema-2.1 reports record requested mode, effective mode, selection basis, explicit-request write authority, performed mutations, live demonstrations, and blind status. Validation fails closed when those facts conflict.
<!-- scruffy-modes:end -->


## What comes out

An audit produces a bundle of three JSON files: `findings.json` (the registry, schema 2.1, stable IDs), `context.json` (capabilities, evidence receipts, checks not run, routing), and `decisions.json` (approve, defer, reject, per item). Everything human-readable is rendered from those files, never written freehand:

| Output | Script |
|---|---|
| Self-contained decision dashboard (HTML) | `scripts/render_dashboard.py findings.json context.json decisions.json audit-report.html` |
| Full Markdown report | `scripts/render_markdown.py findings.json context.json decisions.json audit-report.md` |
| 150-word decision brief: verdict, at most three items to decide, cleared suspicions, checks not run | `scripts/render_brief.py findings.json --context context.json --decisions decisions.json --output brief.md` |
| Shareable one-pager with selected highlights and a registry hash (not audit certification) | `scripts/render_onepager.py findings.json context.json onepager.html` |

Other useful entry points:

- `scripts/scaffold_audit.py --audit-id <id> --target <desc> --title <t> --out <dir>` starts a structurally valid draft bundle with placeholders and unverified observations; it does not perform an audit. Add `--mode redesign --repository-write-authority authorized` when implementation is explicitly authorized, and repeat `--supplied-screenshot <path>` to copy PNG, JPEG, GIF, or WebP evidence into the bundle.
- `scripts/scan.py <url-or-file>` collects static leads from the rule packs and lists the operated checks that a static pass cannot run.
- `scripts/rule_engine.py page.html --output leads.json` runs the rule packs on their own. Add your own pack with `--pack`; see [`references/rule-packs.md`](references/rule-packs.md).
- `scripts/validate_audit.py findings.json --context context.json --decisions decisions.json --dashboard audit-report.html --markdown audit-report.md` rejects improvised categories, contradictory modes, unauthorized writes, unresolved evidence IDs, missing captured files, and editorial findings without a review receipt. Pass `--baseline` and `--baseline-decisions` on a repeat audit. Two opt-in gates close the fix loop: `--require-fix-packets` fails when an open critical or high finding carries no executable fix packet, and `--verification verification.json` (with `--baseline`) refuses to accept an item as fixed when the baseline promised an executable check and nothing ran it.
- `scripts/migrate_decisions.py previous-decisions.json findings.json decisions.json --prior-registry previous-findings.json` carries decisions into a new revision.
- `scripts/verify_fixes.py findings.json --decisions decisions.json --execute` runs approved `argv` acceptance checks and writes `verification.json` without touching the registry. Legacy shell strings additionally require `--allow-shell`; otherwise they remain `not_run`.
- `scripts/outcomes.py findings.json:decisions.json:verification.json ...` (one triple per revision, oldest first) reports approve, verify, and reopen rates per category and names rules that keep firing but never get approved.

Report markers and browser-storage keys keep the internal `anti-slop-*` namespace from the project's former name so old registries and dashboards still load. Invocation is unaffected.

## Repair

The repair stage lives in [`mop/`](mop/); the path is kept for automation compatibility and is not a separate product. It consumes an audit bundle read-only, acts only on approved items under explicit write authority, renders its own decision dashboard, and hands the result back for re-audit.

```sh
python3 mop/scripts/mop_run.py <bundle-dir> --authorized --out <bundle-dir>/repair-dashboard.html
```

The audit dashboard puts findings and decisions before the detailed review method. Filters affect active findings and enhancements; strengths and closed history remain visible. Each edit reports whether it saved in this browser, and a detected change from another tab stops the save rather than replacing that value. Download decisions for a portable copy.

Feedback buttons distinguish a problem, preference or question in the existing developer note. Select a screenshot point to attach percentage coordinates; keyboard activation selects its center. These notes preserve decision exports and do not approve a repair. Evidence fragments reopen their disclosure on direct navigation and reload.

The **Developer handoff** section lists approved active work and previews the exact instructions before **Copy AI handoff** copies them. The handoff includes the target, approved item IDs, `scripts/verify_fixes.py --execute`, and the absolute bundle directory for `verification.json`. Copying does not start a repair. **Undo last edit** restores a decision or note while retaining decision history; imports can also be undone during the session. [`references/fix-loop.md`](references/fix-loop.md) governs implementation; [`references/dashboard-ux.md`](references/dashboard-ux.md) documents the interface and its verification boundaries.

Prefer an argument array for each command check:

```json
{"kind": "command", "argv": ["python3", "-m", "unittest", "discover"], "timeout": 60}
```

The verifier runs these arguments directly. A legacy `run` string uses a shell
only when the caller explicitly adds `--allow-shell` alongside `--execute`.
Review the commands and target before execution: both forms run local code with
your permissions. The verifier is not a sandbox or a network access policy.
Review the commands in `findings.json` or the rendered fix packet; the
verification preview shows selection and status, and omits command text.

Use `--max-seconds` to cap each check's timeout and `--max-output-bytes` to bound
capture per output stream. Checks receive a small documented environment; the repeatable
`--env-allow NAME` flag explicitly passes an additional variable. Raw process output and command
text are omitted from new verification receipts. Author-supplied descriptions
and imported evidence still need review before sharing.

New receipts also carry a versioned observation manifest linking the run to
its inputs, checks, target state, and collected or imported results. Check a
receipt against the current target explicitly:

```sh
python3 scripts/observation_manifest.py verification.json --registry findings.json --decisions decisions.json --cwd .
```

Without `--cwd`, validation checks the supplied documents but does not establish
target freshness. Git fingerprints have declared exclusions and size limits;
unavailable content evidence stays unavailable. Historical receipts remain
readable, but cannot supply the new run and target bindings. A hash proves a
byte relationship, not that a compromised host or a supplied result is truthful.
It also does not establish that a local checkout matches a deployed URL or that
an acceptance check adequately tests the finding. Those require separate review.

## Reference grounding

When a design-reference search is available, Scruffy checks a structural choice against shipped products before judging or proposing a direction, and records named patterns and citations rather than pixels to copy. Mobbin MCP is the connector this repository is tested with; it is optional, external, and needs a paid Mobbin plan. Claude users can add it from the [connector directory](https://claude.ai/directory/connectors/mobbin) or with:

```sh
claude mcp add mobbin --scope user --transport http https://api.mobbin.com/mcp
```

Live references rank below the user's own verdicts, constraints, and taste evidence. Rules for queries, precedence, citation, and false positives are in [`references/reference-grounding.md`](references/reference-grounding.md).

## Repository layout

```text
SKILL.md              runtime instructions; the only file agents execute
references/           protocols SKILL.md loads on demand (taxonomy, contract, verification, scoring, durability, blind audit, rule packs, output schema, fix loop)
schema/               canonical data: taxonomy.json, audit-contract.json, sentence-slop-pack.json, rules/*.json
principles/           cited research corpus, source registry, and the per-source ledger
scripts/              Python standard-library tooling; dashboard regression tests also use Node
evals/                fixtures: triggers, archetypes, sentence slop, durability, continuity, review routing, web fixtures
mop/                  approved-repair stage (own SKILL.md, tests, and interop key)
.claude-plugin/       plugin.json and marketplace.json
skills/scruffy/       generated Claude discovery adapter; do not edit
agents/openai.yaml    Codex UI metadata
AGENTS.md             maintainer contract (source-of-truth map, DRY edit routes, definition of done)
```

`references/taxonomy.md`, `references/audit-contract.md`, `skills/scruffy/SKILL.md`, and the two marked blocks in this README are generated. Edit `schema/taxonomy.json` or `schema/audit-contract.json` and run `scripts/taxonomy_contract.py --write` or `scripts/audit_contract.py --write`.

## Validate

Run the same entry point used by CI:

```sh
python3 scripts/check.py
```

It discovers regression scripts in both `scripts/` and `mop/scripts/` and runs
the package and contract validators. Use `python3 scripts/check.py --list` to
inspect the current checks. Python tests use the standard library; dashboard
JavaScript tests also require Node. Local runs explicitly skip those tests when
Node is unavailable; CI requires Node. Source corroboration that depends on
unavailable private transcripts is reported separately.

When Claude Code is installed, also validate both plugin packages:

```sh
claude plugin validate .
claude plugin validate mop
```

For a focused development smoke check:

```sh
python3 scripts/run_evaluation_smoke.py
```

The [smoke fixtures](evals/smoke/README.md) exercise static lead detection,
legitimate controls, repair acceptance, and failed or skipped verification.
They test the harness; they are not a live-browser or comparative benchmark.

Passing these checks verifies the tested tooling and contracts. It does not prove
that a live app audit occurred, that every defect was found, or that Scruffy
outperforms another reviewer.

## Maintaining and contributing

Read [`AGENTS.md`](AGENTS.md) before changing anything; it maps every canonical source to its generated projection and defines what counts as done. [`CONTRIBUTING.md`](CONTRIBUTING.md) covers adding a rule pack of your own (local, uncommitted, no review) versus adding a principle to the shared corpus (source registered, ledger row added, regression plus false-positive guard, forward test on a target the rule was not written against). Transcripts used for research are gitignored and never redistributed.

[`SECURITY.md`](SECURITY.md) has the reporting route and the threat model. The short version: a skill runs on your machine with your file access, and the JSON an agent writes about an audited product is as untrusted as the product itself, so evidence paths are confined to their bundle, dashboards escape what they render and link only over `http(s)`, and commands run as an `argv` with no shell unless you opt in. Read a fix packet's commands before passing `--execute`.

## Quality and implementation

The current toolkit includes static lead detection, audit scaffolding, evidence
and decision validation, report rendering, approved-repair handoffs, executable
acceptance checks, and repeat-audit outcomes. Browser operation and specialist
analysis depend on the host's available tools. Scruffy does not currently ship
an automatic Playwright, axe, Lighthouse, or security-scanner integration.

Improvements follow a small implementation-and-review loop:

1. **Define the outcome.** Name the failure, canonical owner, allowed changes,
   acceptance checks, and a legitimate case that must keep working.
2. **Implement a bounded change.** Preserve compatibility and keep unrelated work
   separate. Change canonical sources and regenerate their projections.
3. **Review independently.** Inspect the diff, reproduce the original failure,
   challenge the proposed fix, and verify behavior through real code paths.
   A repair commit or changed assertion is not proof of a repaired product.
4. **Verify and document.** Run the required checks and, for meaningful behavior
   changes, a fresh neutral forward test. Record incomplete checks and update
   these instructions to match demonstrated behavior.

The implementer and reviewer may use different agents. Neither role can grant
itself additional authority or treat its own completion message as verification.
The maintainer contract in [`AGENTS.md`](AGENTS.md) defines the required gates.

Planned improvements are automatic evidence collection, optional specialist-tool
adapters, a lighter path for constrained repairs, and comparative evaluation of
accuracy, false positives, regressions, and cost. These are development goals,
not installed capabilities or evidence of competitive superiority. Evaluations
must distinguish workflow checks from actual discovery and repair outcomes; a
healthy control may correctly produce no findings.

## Evaluation and user research

The [product brief](references/product-brief.md) defines the initial user and task.
The [comparison coordinator](references/comparison-study.md) prepares frozen trial
packets and summarizes externally supplied, reviewed results; it does not run models
or certify independence. Incomplete studies produce no aggregate comparison.

The [user-study kit](references/user-study-kit.md) provides recruitment drafts,
neutral session tasks, and observation fields. The [public-proof kit](references/public-proof-kit.md)
provides case-study, release, and portfolio templates. These are research tools and
preparation materials, not evidence of adoption or competitive superiority.

## Boundaries

Scruffy is framework, agent, browser, and operating-system agnostic. It issues no security certification, no accessibility conformance claim from a sample, no performance verdict without a runtime measurement, and no AI-authorship verdict from visual resemblance, sentence statistics, perplexity, passive voice, or rhetorical pattern. An audit-only request never produces source changes. Passwords, cookies, tokens, and browser-storage contents are off limits. Where a capability is missing, the check is recorded as not run instead of inventing a result.

## Credits

The corpus distills and attributes work from Kole Jain, Sergei Chyrkov, DesignCourse, UI Collective, Nielsen Norman Group, Deque Systems, Eleken, Kevin Powell, Tim Gabe, Baymard Institute, Y Combinator Design Review, Steven Haney, W3C, web.dev/Chrome, MDN, Refactoring UI, Practical Typography, Edward Tufte, and Jon Yablonski's Laws of UX. Exact provenance is in `principles/SOURCES.md` and `principles/SOURCE_LEDGER.md`. No source text is reproduced.

## License

MIT; see `LICENSE`. The license covers this repository's text and code. Cited works remain their authors' own.
