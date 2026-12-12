# Scruffy maintenance review

Reviewed commit `ea87c0b` on 2026-12-12. This is a maintainer report. Keep it out of the runtime prompt.

**Fix evidence quality before expanding coverage.** Two misleading leads produced reproducible failing checks. A third case hid a real overwrite behind a reassuring observation. The most useful efficiency gain is to avoid investigating the wrong result. The easiest measurable saving is to return a compact index of evidence.

Scope covers the single-page probe, replay path, skill routing, reporting and evaluation. The three browser experiments below used synthetic local HTML, Playwright 1.61.1 and Chromium 149.0.7827.55. They establish failure modes, not prevalence. This was an informed review. It does not measure blind detection, hosted behavior, adoption or model billing.

## Reproduced findings

Use [probe.py](scripts/probe.py) with a fresh output folder and an existing Playwright installation. Use [check_flow.py](scripts/check_flow.py) on each generated plan with the same target file and a separate fresh output folder. These are minimal reproduction recipes for the combined page and the isolated cancellation case.

```sh
python3 scripts/probe.py --target-file "$PAGE" --tool-root "$TOOLS" --output "$OUT" --execute
python3 scripts/check_flow.py --target-file "$PAGE" --tool-root "$TOOLS" --plan "$PLAN" --output "$REPLAY" --execute
```

### 1. A different section can supply the save claim

**High confidence.** Place a persistent “Saved” status in one section. In another, put a text input and a Save button that displays “Rejected. Try again” and retains the draft in memory. Give that section no persistence promise. The probe reported that the draft section said “Saved”. Its plan failed at step index 4 when reload cleared the value. This proves the value disappeared. The local save never succeeded.

[waitText and the save branch](scripts/probe.mjs#L159-L234) combine section text with every live status on the page. They search for success first. Even “not saved” contains the success word. The generated plan waits 1.5 seconds and reloads without asserting a new acknowledgment.

**Change first.** Snapshot relevant status before clicking. Observe success and rejection together. Require an action-linked transition or an explicit project signal. Allow a shared toast when its owner is known. Preserve ambiguous evidence as an observation. In replay, assert the acknowledgment before reload and wait for the reopened view to finish loading.

**Acceptance.** Cover an unrelated status, an unchanged prior success, a negated success, a brief rejection, and an intentional shared toast. Detect a real acknowledged loss. Fail the replay for the lost value only after the correct acknowledgment. A missing prerequisite must be distinguishable from the original defect.

### 2. Different text can produce an invented reply order

**High confidence.** Give a Search input a synchronous handler that displays the query and increments an edit counter. No requests occur. Entering `ab` directly shows `ab edits 1`. Entering `a` then `ab` shows `ab edits 2`. Both show the current result. [The probe](scripts/probe.mjs#L298-L314) said an earlier reply arrived last. The generated whole-section text assertion failed at index 4 on the counter alone.

**Change first.** Describe the difference literally. Compare an identified result with the active query. Require observed request order and application of the older result before assigning that cause. Reuse [response gates](references/browser-checks.md#L67-L84) where a fixture specifies the endpoint and payload. For client-only flows, use a product signal or leave the cause open.

**Acceptance.** Keep the counter example, a debounced single request, and a correctly discarded older reply clear. Catch an older reply that actually replaces the current result. Verify the same assertion fails, passes after repair and fails after reintroduction.

### 3. Cancellation can look consistent before the overwrite

**High confidence.** In one section use a field containing `accepted`, Start scheduling a write of `overwritten` after 5 seconds, and Cancel setting a status element with role `status` to “Cancelled” without clearing the timer. [The probe](scripts/probe.mjs#L240-L263) reported consistent. A separate direct browser run read `accepted` at about 4 seconds and `overwritten` at about 5.3 seconds after Cancel.

**Change first.** Record the observation window and whether the outstanding work settled. Use a controlled late response or fixture completion event. If settlement is unknown, report the bounded observation and leave protection unverified. A longer fixed wait moves the same gap. Keep the existing disposition keys where possible.

**Acceptance.** Pair late overwrite with ignored late work, actual cancellation, dismissal that permits continued work and an unresolved callback. A flow with no tracked fields or result must not receive credit for preservation.

## Other gaps from source inspection

These are engineering risks. The review did not operate these cases.

| Priority | Evidence and consequence | Smallest useful change and test |
|---|---|---|
| First | [Entry point](SKILL.md#L10-L26) recommends execution before choosing a promise. [Discovery](scripts/probe.mjs#L141-L172) uses fresh contexts but permits same-origin requests. Save includes Publish and Submit. Other buttons can start work. A fresh browser leaves server state shared. | Choose the flow and disposable target first. Offer inventory without clicks and explicit section, action and probe selection. On a two-form test page, assert zero edits, clicks and writes outside the chosen flow. Keep broad exploration opt-in. |
| First | [Retry](scripts/probe.mjs#L211-L220) can produce a candidate without a plan. A retry without success wording can disappear from the results. [Completion](scripts/probe.mjs#L270-L291) can also flag text growth with no plan. [Tests](scripts/test_probe.py#L72-L90) check for plans per page and compare sets of sample names. One passing sample can hide missing coverage within it. | Track each attempted transition by control and probe. Require a plan or an explicit reason per candidate. Assert the exact failed step and evidence. Exercise repeated rejection, no acknowledgment, and two defects in one section. |
| Next | Completion compares link counts and text growth. Unrelated help text can grow while a same-length replacement can escape detection. | Bind the claim to the promised result. Check availability at the claim with an immediate assertion. Pair delayed availability with harmless text growth and a valid empty result. |
| Next | [Plan creation](scripts/probe.mjs#L153-L166) uses section names plus probe suffixes. Two matching controls in one section can reuse a filename. Discovery and replay use different waits. | Include a stable control identifier and detect collisions. Verify two independent plan paths, distinct contents and the same triggering condition on replay. |
| Next | [Output](scripts/probe.py#L28-L46) lists every observation. The run deadline can leave partial evidence. Completed describes execution even when checks were skipped. | Report attempted, verified, unresolved and skipped separately. Keep partial receipts on interruption. Test a timeout after one lead, a clean rerun in fresh output and a page with no eligible controls. |
| Later | [Enumeration](scripts/probe.mjs#L55-L81) recognizes selects and editable elements, but text probes depend on inputValue. English keywords miss other wording. | Publish actual coverage by control type. Mark unsupported controls explicitly. Add targeted adapters only when real flows require them. Test a select, editable region and localized status. |

## Token costs and opportunities

Measured locally with js-tiktoken 1.0.21 and o200k_base. Each count encodes the complete UTF-8 file separately, including Markdown. These are input sizes for one encoding. Tool wrappers, images, reasoning, output, cached input and model-specific tokenization vary.

| Input | Tokens |
|---|---:|
| Root skill | 1,716 |
| State integrity | 944 |
| Human control | 1,297 |
| Browser checks | 1,860 |
| Save proposals | 1,391 |
| Project fixtures | 501 |
| Principle routing | 771 |
| All seven, for comparison | 8,480 |

1. **Keep selective loading.** Root plus state costs 2,660. Root plus human control costs 3,013. Loading all seven for a state question would add 5,820 tokens. The skill already routes selectively. This difference is avoidable exposure, not a measured improvement over current sessions.
2. **Use the existing summary first.** On the combined seven-observation example, the table cost 295 tokens and the full JSON cost 1,399. Reconstructing the existing compact JSON summary from the same report cost 51. A proposed summary including each candidate's probe, selector and plan path cost 94. That saves 201 tokens (68%) versus the table on this example. Paths affect counts. Keep reasons for blocked or skipped checks visible. Fetch individual evidence by ID before making a judgment. A second call for the full report can erase the saving.
3. **Keep detailed evidence on disk.** Include short relative paths and changed observations on rerun. Retain full receipts, hashes, failed assertions and healthy comparisons. Read the screenshot only when it resolves a visible-state question. Avoid echoing the table, JSON and receipt together.
4. **Trim duplication last.** The [validator](scripts/validate_skill.py#L56-L64) checks words. Track encoded size separately. Trial moving the example plan and detailed action list into the existing runner reference. Keep safety, scope, proof requirements and stop conditions in the root. Reject the edit if extra reference reads cost more or reduce correct replay.
5. **Reduce browser work separately.** Select relevant probes before opening contexts. Reuse a control inventory within one unchanged revision. Preserve isolated contexts for independent checks. Faster execution alone says nothing about tokens.

To reproduce the size comparison, use `getEncoding("o200k_base").encode(text).length`. For the compact rows use single-line JSON with status, report path and summary counts. For the proposed index use status, summary counts, a leads array of probe/control/plan triples and the report path. The token sample included the three sections under test plus the unrelated status. The first cancellation message was an inline span without a live role. The isolated timing test added that role so the probe recognized cancellation.

## Decision and evaluation plan

Ship in small changes. Start with scope and claim ownership, then settlement and replay fidelity, then compact output. Keep the existing CLI, evidence files and repair compatibility. Leave the legacy audit and research library off the default path.

- **Regression gate.** Turn each recipe into a fixture with a healthy neighbor. Assert the control, transition, evidence, proposed cause and failed step. Keep a valid save, successful retry and correct latest result passing. Run the full browser-enabled suite and plugin validation.
- **Independent comparison.** Use unseen tasks across local and service-backed flows. Balance healthy cases and defects. Compare unaided, current and revised workflows with the same model, tools, time limit and environment. Use fresh sessions and randomize order. Freeze reports before revealing expected outcomes. Exclude these published examples from blind testing.
- **Measure the whole job.** Record true and false findings, missed defects, unresolved checks, healthy cases cleared, reproducible checks, setup time, tool calls, uncached and cached input, output, and elapsed time. Report paired differences and medians by task. Include failed runs and the cost of verifying a clean flow. Separate discovery from replay.
- **Decision rule.** Reject a cheaper workflow that loses a known defect, invents a cause, skips a required control or weakens replay. Prefer a compact default only if end-to-end tokens fall without reducing verified coverage. Publish sample size and uncertainty. The [prior comparison](PLAN.md#L38-L49) tied on detection and did not measure savings.

This review proposes changes. It does not change runtime behavior or establish release readiness.
