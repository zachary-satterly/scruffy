# Dashboard review and handoff

The dashboard helps a product reviewer decide what should change and gives a
developer an exact work list. The same person may perform both roles. The agent
receiving a handoff still follows Scruffy's authority and verification contract.

## Interaction model

1. Read the outcome and limitations, then inspect findings and their evidence.
2. Choose approve, defer, reject, or leave an item undecided; add a developer note.
3. Review the approved active work and the exact handoff before copying it.
4. Give the copied instructions to an authorized implementation session.
5. Review verification in a later audit revision. Approval and copying never
   change a finding's lifecycle status.

The review method is available in a disclosure after the active review. Navigation
opens that disclosure when following Scope & evidence. Print opens disclosures
temporarily, then restores the reader's prior state.

## Design decisions

Three compositions were considered during maintenance:

- A report-first document preserves a familiar report sequence but puts decision
  controls after the product, task, capability, routing, and scoring tables.
- A two-pane workbench could keep evidence beside selection, but introduces
  selection state and a second navigation model before its benefit is tested.
- A review-first document keeps findings, decisions, and the handoff together,
  with the detailed method available on demand. This is the implemented direction.

These are design alternatives considered from the existing interface, not three
user-tested prototypes. The choice remains subject to human usability research.

Preserve the established white/red brand, serif finding headings, and readable
document structure. Repeated identical title/lead text renders once as a heading;
distinct plain-language explanations remain visible. Color changes on decision
focus provide modest orientation. They run only when reduced motion is not
requested. There is no entrance or idle animation.

## State and recovery

- Filters apply only to active findings and enhancements. Strengths and terminal
  history remain available regardless of the filter. Selected filters expose
  pressed state, and a count describes the visible active set.
- Decisions persist under the compatible browser-storage key. Every write checks
  that the saved value still matches the value last read or written by this page.
  A mismatch stops that write and tells the reader to export before reloading.
  This protects against observed sequential conflicts; localStorage is not a
  transactional multi-user database and this is not a real-time collaboration guarantee.
- Storage failure leaves the edits in the current page for export and displays
  a warning both in the decision summary and at the edited item. It never reports
  a failed write as saved.
- Undo keeps up to thirty session snapshots. Consecutive note input during one
  edit is grouped; decision history records the state being undone. Undo itself
  does not erase history. Reload clears the undo stack, not saved decisions.
- Import validates audit, revision, item identity, destination, and terminal
  history before replacing the current decisions. A valid import is undoable in
  that session. This is explicit replacement, not automatic history merging.
- No approved active items means an empty work list and a disabled copy action.
  Clipboard failure leaves the complete preview available for manual copying.
- The work preview lists approved active items only. The embedded decisions
  document remains complete, including deferred, rejected, and historical items.

## Verification boundaries

`scripts/test_dashboard_decisions.py` executes the generated JavaScript in Node,
including revision binding, malformed imports, active filtering, storage failures,
sequential tab conflicts, handoff content, undo, note grouping, and print restoration.
Rendering tests also preserve distinct lead/title content, review-first order,
finding-label contrast on the actual page surface, and a named review-count group.
These checks do not establish browser usability or accessibility conformance.

A live maintainer walkthrough exercised desktop review, approval, notes, handoff,
clipboard feedback, reload persistence, and 390- and 320-pixel layouts. No horizontal
document overflow was observed at those narrow widths. A separate neutral agent
operated the review and recovery flow and identified repeated finding titles,
which were subsequently removed. That session encountered a real concurrent
maintainer edit; it was disclosed and ceased. It was not a fully isolated blind run.

Human developer–reviewer studies, complete assistive-technology testing, measured
performance budgets, broad browser coverage, and the plan's independent human
release gate remain open. The repair-stage dashboard now also previews the exact handoff, records actual
decision/note edits with prior history, exposes pressed decision states, and leaves
timestamps unchanged during copy/export. Its choices are session-only until exported.
An explicit warning explains refresh/close loss; changed pages request the browser's
leave-page confirmation (browser support varies). Export does not clear that guard,
because a download request or clipboard promise cannot prove the user retained a file.
Human acceptance of the repair-direction layout and reload persistence remain open. Do not present this increment as a completed dashboard
work package or evidence of improved customer outcomes.

## Repair-stage checks

`mop/scripts/test_repair_dashboard_state.py` executes its generated script in Node.
It checks repeat-copy stability, exact preview parity, real-edit history, terminal
record preservation, pressed state, and clipboard recovery. These are behavior
checks, not proof of the plan's human usability or visual-design gate.
The neutral browser review confirmed decision counts, note/history previews, and
keyboard selection. Clipboard contents and download completion could not be
verified through that browser session; success feedback alone is not that evidence.


## Repair evidence navigation

Finding and Sources & method form a labeled tab set. Arrow keys, Home and End
move selection and focus; Tab reaches the selected panel. Developer notes have
persistent labels. Category names remain visible without their machine keys;
item identities remain in data attributes and exports. These refinements preserve
the document layout and introduce no extra animation.

The clean-install engineering walkthrough reproduced two path failures. Repair
preparation now rejects a directory output before writing preparation artifacts,
and verifier receipts default beside the registry when the bundle is elsewhere.
The README names an HTML output file explicitly.


## Subsequent desktop acceptance checks

Chrome desktop export was verified beyond success feedback: the operating-system
clipboard matched the complete handoff preview, and the downloaded decision JSON
matched the embedded decision document. The browser-session clipboard API had
returned empty; that API response did not describe the operating-system clipboard.
This proves the tested desktop path, not every host or browser.

Rendered text sampling found low-emphasis instructions at 4.41:1 on the page
background, and a neutral reviewer found small red header text at 4.46:1. The
instruction token now matches the audit dashboard's darker token (5.83:1 on that
background); header text uses the secondary text color. Regression checks protect
these pairs against the [ordinary-text contrast criterion](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).
This is a bounded contrast check, not a conformance statement.

Repair preparation also refreshes an empty directions scaffold after work becomes
approved. It preserves supplied top-level metadata, leaves generated directions
unselected, and never replaces nonempty authored groups. Reopening without another
change leaves the file untouched.

## Reused local browser tooling

Standalone Playwright and axe checks reused already-installed dependencies against
the generated audit and repair fixtures. The audit scan found 22 finding labels
below ordinary-text contrast on the gray page. A darker text-only brand token
corrects that shared style; the review-count strip now has a group role supporting
its accessible name. A neutral review also found the summary outside landmarks;
it now occupies a named region, and decision/note controls include finding identity
in their accessible names. Subsequent scans reported no violations for the selected
WCAG A/AA rules. The remaining audit scan manual-review item is an aria-hidden
decorative arrow, not a control or text label.

Both fixtures fit 320-, 390-, and 1280-pixel viewports without horizontal document
overflow. Standalone runs captured browser traces, screenshots, navigation timing,
paint, LCP and CLS. These are single local Chromium samples, not field Core Web
Vitals, interaction-latency coverage, a performance comparison or full accessibility
conformance. Installed runner availability removes the local measurement-tooling
blocker; human assistive-technology and usability checks remain open.


## Anchored feedback and persistent browser checks

Problem, Preference and Question actions append to the existing developer note
without changing the decision. Notes support multiple lines. Selecting a point
on attached evidence adds its caption and percentage coordinates; keyboard
activation uses the documented center and moves focus to the note. This is
screenshot-relative feedback, not a live DOM inspector or arbitrary keyboard
point picker. Resolved findings expose no comment controls. Notes remain in the
existing decisions export and handoff; no new schema fields are introduced.

Direct fragments and hash changes open enclosing disclosures, including the
Scope & evidence section. The default unlinked document remains collapsed.
The optional browser runner preserves the corresponding navigation regression,
plus note/decision persistence and keyboard/pointer evidence-comment cases, in
`evals/browser-plans/`. Browser tests use public synthetic data. Human acceptance
and full assistive-technology evaluation remain open.
