# State integrity in review and operational flows

This module turns the feedback and provenance principles into operated checks.
Use it for fact review, generation, submitted jobs and dashboards that summarize
work. It supports the short flow report; it is not another finding taxonomy.
Record each applicable probe as performed, not run or not applicable, with a reason.

## Trace the state before judging it

Identify what the user sees, what the action submits, what the producer supplies,
and what the consumer considers authoritative. Inspect the supplied validator,
type or producer when a flag's meaning affects the conclusion. A component fixture
can reproduce an output but cannot establish an absent backend or parent contract.
Existing tests are hypotheses about that contract, not an independent answer key.

| Probe | Operated evidence | Counterexample to test |
|---|---|---|
| Submitted versus edited facts | Submit known synthetic values, hold work pending, edit or omit a field, then compare visible state with the captured submitted payload and displayed pending state. | Editable next-run drafts are valid when the interface clearly separates them from the running submission; no requirement to freeze every editor. |
| Pending, retry and cancellation | Delay or reject a response within a permitted fixture; observe acknowledgement, duplicate activation, recovery and cancel effects. | A short operation or honest indeterminate state is not defective merely for lacking a percentage or stage list. |
| Out-of-order results | Start two requests with different identities; resolve the newer one before the older one and inspect which result owns the visible current state. | Explicit history or concurrent-job views may preserve both results. A late response is harmful only when it replaces or mislabels the active task. |
| Progress provenance | Hold backend/stage events constant while elapsed time advances; compare numeric/stage claims with their inputs. | A clearly identified estimate is different from claimed measured completion. Unknown progress is valid. |
| Locally correctable eligibility | Trace the producer's blocking flag; fix a missing value, clear it, and test omission separately. | An independent upstream restriction may legitimately remain; an explicitly supported anonymous flow may permit omission. Do not prescribe bypassing a backend rule. |
| Revised input and saved edits | Change source values under a stable identity; test both intentional draft preservation and a real source revision, including any revision key the parent supplies. | Retaining deliberate edits is often correct. Missing version provenance is unresolved until the actual parent contract is observed. |
| Unknown, empty and partial metrics | Compare missing input, an observed empty collection and a partially observed population; inspect the denominator and the meaning of any timestamp. | A statistic may use known samples when the population and omissions are explicit. An empty fixture does not prove production data loss. |

Keep different causes separate, but do not multiply one cause into findings for
each symptom. Report actual output and user consequence. A callback payload proves
submission, not downstream acceptance or publication. A missing-value cast proves
a rendered value, not that live data currently contains that input. A failed test
may identify a stale assertion rather than a broken interface.

## Accessible updates and timing

Inspect applicable status messages and focus behavior using the accessibility tree
and operated state transitions. Identify the relevant criterion rather than
requiring `role=alert` everywhere; some changes are not status messages, and a
change of context has different obligations. Record human screen-reader checks
separately. For indeterminate progress, ARIA permits omission of the current numeric
value; never invent measured completion to satisfy an apparent widget requirement.

See [WAI-ARIA progressbar](https://www.w3.org/TR/wai-aria-1.2/#progressbar) and
[WCAG status-message guidance](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html).
[React's state snapshot explanation](https://react.dev/learn/state-as-a-snapshot)
explains one implementation mechanism; it is not a cross-framework defect rule.

For editable text fields with save feedback, use the [proposal compiler](browser-proposals.md)
to turn observed controls and source-backed expectations into persistence/recovery
plans. Unsupported flows stay explicit; do not invent a save acknowledgment.

## Admission and verification

The expanded probe matrix is a maintainer procedure informed by repeated isolated
component evaluations, not a controlled usability result. Principles §35 records
its provenance and guards. Use synthetic public regression cases to check that both
harmful and legitimate states remain expressible; finding accuracy still requires
an operated target and independent review. Record the resulting evidence in the
short flow report. Only an explicitly requested legacy bundle uses its full audit contract.
