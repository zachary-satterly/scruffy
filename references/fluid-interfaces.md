# Fluid interfaces and human control

Use this module when motion mediates a task, or an AI-assisted flow proposes,
changes or acts on user content. Static surfaces do not need added motion or AI
controls. Record each applicable probe as performed, not run or not applicable.
Principles §36 supplies provenance; this procedure adds no category, capability
key, blanket timing threshold or automatic detector verdict.

## Operate the transition, not just its endpoints

Record the trigger, initial state, intermediate state, resulting state, input
method and observed consequence. Repeat with the next intended input while the
transition is still running. Capture evidence at the point where intent and
visible state diverge; an endpoint screenshot cannot prove interruption behavior.

| Probe | Evidence to collect | Healthy counterexample |
|---|---|---|
| Acknowledgement | Activate the control; distinguish visible acknowledgement from actual completion. Inspect any artificial wait and whether another activation duplicates work. | Honest pending feedback while real work continues; no universal millisecond cutoff and no invented progress. |
| Interruption and redirection | Open then close, reverse direction, or select another item before motion ends. Inspect final state, stale callbacks, focus and hit targets. | A brief protected commit phase can legitimately refuse cancellation when the boundary and ongoing state are clear. Do not interrupt irreversible work merely to make motion fluid. |
| Spatial continuity | Track the same element or selection through drill-down, return and reordering; inspect origin and destination in rendered frames. | A deliberate asymmetric transition may communicate a different destination. Matching a spring or a native gesture is not required. |
| Input remains usable | Try rapid keyboard and pointer actions, then reduced-motion mode. Verify final visibility, focus restoration and operability without waiting for an animation event. | An immediate state change with no animation is fully valid. A disabled control during a real prerequisite is not automatically a defect. |
| Motion serves the task | Identify whether motion communicates feedback, state or spatial relationship; operate a repeated task and inspect interference. Measure runtime before alleging jank. | Quiet interfaces, brand-approved treatments and purposeful rare transitions may differ. Source CSS, an easing name or a duration alone cannot prove performance or usability harm. |

For reduced motion, respect the project's explicit requirement and preserve all
functionality. A zero-duration transition must not prevent cleanup, reveal hidden
controls or leave focus trapped. Keep screenshot stabilization separate from
motion testing: disabling animation for a baseline proves nothing about its use.
Gesture-only operation requires an applicable accessible alternative; native
phone demonstrations do not mandate web gestures, haptics or inertia.

## Correction and dismissal in AI-assisted work

Choose a representative task, then inject a permitted synthetic partial mistake
or unexpected suggestion. Observe whether the user can identify the affected
content, correct only that part, dismiss the suggestion and retain unrelated
accepted work. Reopen or regenerate where applicable to check that correction is
not silently lost. Reuse the request-identity and producer/consumer probes in
[state-integrity.md](state-integrity.md) rather than duplicating them.

Separate correcting an output, requesting another attempt, cancelling pending
work and undoing an already completed action. A UI dismissal does not prove a
backend job stopped. A justified immutable record can provide an amendment or
new version; not every output needs inline editing. Where reversal is impossible,
inspect truthful explanation and available recovery rather than prescribing a
fake undo. Test failure scenarios appropriate to the actual feature, not an
invented demand that every product become conversational.

In Scruffy's own decision surfaces, distinguish an observed defect, uncertainty
and a user's preference in the existing evidence and decision fields. When
annotation is available, anchor the comment to the operated element and state;
otherwise provide a precise locator and screenshot instruction. Preserve the
original observation through review, repair and re-audit. Selecting an element
or liking a prototype does not authorize unrelated source changes.

## Compare meaningful alternatives within scope

For authorized design exploration, preserve supplied product facts, design tokens
and accepted exceptions. Record assumptions separately; retrieve only guidance
relevant to the surface and task. A missing reference is an unknown, not permission
to invent product truth. Follow [reference-grounding.md](reference-grounding.md).

After the direction ladder selects a direction, prototype the consequential
interaction when the choice remains uncertain. Use a small set of working
alternatives that differ in hierarchy, density or interaction, with the same
realistic content and task. Show them at usable size in context, with keyboard
operation and reduced motion. Do not create decorative variants or repeat the
whole ladder for a small approved repair. Record the user's choice and rationale;
agent preference is not a usability result. Keep experiments separate from
production until their integration is authorized.

## Preserve verification

For a repaired behavioral problem, reuse the original setup, action and expected
outcome in an executable regression when tooling permits. Record environment,
fixture and source revision, and retain failed attempts. A skipped, weakened or
self-healed assertion cannot establish repair; a retry pass must disclose the
initial failure. Where execution is unavailable, retain a manual acceptance check
and mark it not run. Use [browser-checks.md](browser-checks.md) for the optional standalone runner.
It executes explicit plans; it is not a visual-baseline service.

## Source and confidence

- [Apple, Designing Fluid Interfaces, WWDC18 session 803](https://developer.apple.com/videos/play/wwdc2018/803/): official transcript sections on response, interruption/redirection and spatial consistency. Native examples inform hypotheses, not universal web rules.
- [Microsoft HAX, efficient correction](https://www.microsoft.com/en-us/haxtoolkit/guideline/support-efficient-correction/) and [efficient dismissal](https://www.microsoft.com/en-us/haxtoolkit/guideline/support-efficient-dismissal/): correct partial errors and reject unwanted assistance in context.
- [Playwright test agents](https://playwright.dev/docs/test-agents): persistent tests; a healer may skip a broken flow, which is not repair evidence.

These are original, attributed procedures reconciled with existing Scruffy rules;
no third-party skill implementation or transcript is redistributed. Confidence
is high about source content, moderate about this procedure's transfer, and
unknown about comparative effectiveness until independently evaluated.
