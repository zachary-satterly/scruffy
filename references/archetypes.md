# Cross-application coverage modules

Select every module that applies. These are minimum probes, not feature requirements. Mark irrelevant states `not applicable` and unavailable checks `not run`.

## Universal web-interface module

- Purpose and primary action at first meaningful render
- Navigation, current location, addressability, back/forward, and reload
- Pointer, keyboard, focus, zoom/reflow, and small-screen operation
- Loading, empty, error, success, disabled, stale, and permission states that actually exist
- Feedback for every state-changing or asynchronous action
- Headings, landmarks, names, roles, relationships, live updates, and contrast
- Content specificity, terminology consistency, hierarchy, density, and identity
- Runtime performance when a trace is available
- Shared implementation blockers when source is available

## Reference, course, or documentation

- Find a known term and an unfamiliar term
- Resume after interruption
- Link/bookmark/share a specific unit
- Traverse sequentially and jump non-sequentially
- Reveal, quiz, transcript, print/export, media, and completion behavior when present
- Long-page readability and sparse-page composition

## SaaS dashboard or operations surface

- Identify the decision each summary supports
- Filter, sort, paginate, change scope, and clear state
- Empty, stale, partial, delayed, and contradictory data
- Drill down and return without losing context
- Role/permission differences and destructive-action confirmation
- Dense-table keyboard and responsive behavior

## Transactional, ecommerce, booking, or payment

- Search/browse → detail → selection → cart/booking → confirmation
- Price, fee, availability, inventory, and date changes
- Validation, retry, cancellation, duplicate submission, and idempotent feedback
- Authentication interruption and return to task
- Trust-critical copy and irreversible-action review

## Lookup or identity resolution

A person supplies an identifier — a name, address, order number, company — and the product decides which stored record they mean. Guest lookups, member directories, order tracking, patient check-in, registry search.

- Cost of a wrong match versus no match; a wrong match is usually worse, because it is confidently actionable
- Real data from every real upstream source, obtained before designing; sources disagree, and one may export explicit household grouping while another merges names and drops it
- Entity grouping: do records mean individuals, households, parties, or companies, and can a record cover someone with no name of their own — a plus-one, a dependent — who must still succeed
- The match ladder stated in order, with a stopping rule and an explicit position on fuzzy matching, which converts a lookup into a graded enumeration oracle
- Matched, ambiguous, and not-found as three distinct designed states; ambiguity resolved by returning the first hit is the wrong-match failure above
- Normalization: Unicode form, atomic versus decomposable letters, punctuation deleted versus substituted, case folding, particles — executed, not read
- Disclosure per outcome: does ambiguity leak existence, does a refusal differ from a rate-limit
- Bulk entry, where the data plausibly already exists elsewhere; the absence of an import path is a finding, not an enhancement
- Inference visibility: every value the importer guessed rather than read is shown and correctable before it is saved

## Form, onboarding, settings, or account management

- Initial, partial, invalid, valid, saving, saved, and failed states
- Labels, help, errors, required/optional distinction, and review-before-submit
- Back/forward, draft persistence, abandonment, resume, and reset
- Conditional fields, progressive disclosure, permission requests, and defaults
- Keyboard order and focus movement after validation

## Data-heavy, analytic, or developer tool

- Query/input → running → partial → complete → failed → retry
- Large result sets, truncation, pagination/virtualization, export, and copy
- Filters and URL/state reproducibility
- Units, precision, time zones, provenance, freshness, and comparison baselines
- Dense keyboard interaction and non-color status encoding

## AI or agent interface

Apply when the interface generates answers, recommends changes, or acts on a user's behalf. Select only the capabilities the product actually exposes. This is a coverage module, not a ninth category; use the existing taxonomy and compatible `agent_ai_behavior` facet. Reuse [state-integrity](state-integrity.md) for asynchronous state and [fluid-interfaces](fluid-interfaces.md) for correction rather than repeating their full checklists.

- **Setup and authority:** distinguish connected, authenticated, permissioned, and ready; show missing prerequisites and recovery. Check the visible scope of tools, accounts, data, and actions before first use and after permission changes. A connected badge alone does not prove an action can complete.
- **Preview and approval:** for consequential actions, make the target, proposed change, scope, and irreversible boundary reviewable. Exercise reject, edit, and approve where offered; changed inputs must not silently reuse approval for a different action. Existing bounded authorization need not trigger a redundant confirmation on every step.
- **Work and completion:** distinguish proposed, queued, running, waiting for input, failed, partially completed, and externally confirmed states that exist. Compare the completion claim with the operated result or tool receipt; generated prose or a finished stream is not proof of an external action.
- **Cancellation and recovery:** stop or interrupt pending work, then inspect what actually completed. Retry failures and partial batches without silently repeating successful actions. If cancellation or undo is impossible, the interface must communicate the boundary and a supported next step; do not demand impossible rollback.
- **Sources and uncertainty:** open cited sources and check that they support the displayed claim and relevant version/date. Distinguish retrieved evidence, generated suggestion, unavailable evidence, and uncertainty. Do not require citations for purely creative output or expose hidden reasoning as proof.
- **Correction and retained work:** correct or dismiss a bad part, regenerate where supported, and confirm unrelated accepted work survives. Test user edits during pending work and late results; distinguish an output revision from reversal of an already executed action.
- **Context and handoff:** check which conversation, files, selected account, and task scope a result belongs to after resume or task switching. Surface stale or missing context before it causes a wrong action; hidden chain-of-thought is not an interface requirement.
- **Usage and limits:** where runs consume user quota or money, make material cost, budget, or duration limits understandable before commitment; distinguish estimates from measured usage. Exercise limit-reached, unavailable-tool, and resume paths with safe fixtures. Do not require invented token precision or an extra budget control for a free, bounded suggestion.
- **Accessible updates:** test streamed content, approval controls, progress, and errors with keyboard and available accessibility evidence; updates must remain understandable without stealing focus or announcing every token.
- **Evidence boundary:** probe external side effects only within the user's authority using safe test data. A mock proves the mock transition, not provider completion, legal compliance, or security isolation. Route specialist questions through the existing ledger and mark unavailable checks `not run`.

## Collaboration, messaging, or realtime

- Create/edit/delete, optimistic state, conflict, reconnect, and duplicate events
- Read/unread, presence, ordering, timestamps, and notification control
- Permission and ownership changes
- Offline queue and reconciliation when applicable
- Dynamic announcements without focus theft

## Media, creative, canvas, or editor

- Load/import, edit, undo/redo, save/export, failure, and recovery
- Selection, focus, shortcuts, context menus, and direct manipulation
- Large-file or long-session behavior
- Playback/recording permission and capability states
- Unsaved work, autosave truthfulness, version history, and destructive reset

## File or media ingestion

- Map the real journey from select, capture, or import through validation, transfer, processing, review or publication, retention, and deletion
- Build a source matrix from formats the product actually promises: file type, size, codec, dimensions or duration, metadata, filename shape, browser or device origin, and batch size
- Compare client-visible acceptance with server-authoritative acceptance; a picker accepting a file is not proof that transfer or processing will succeed
- Exercise per-file and batch progress, cancellation, retry, resume, duplicate submission, reordered completion, and partial success without collapsing the batch into one false status
- Distinguish transfer failure from downstream thumbnailing, transcoding, scanning, moderation, indexing, storage, quota, or publication failure in user-visible state and recovery
- Stress Unicode and long filenames, orientation, color profile, timestamps, location metadata, zero-byte input, misleading extensions, and valid-but-uncommon formats without exposing sensitive metadata unnecessarily
- Verify that held, rejected, or review-required items have literal status and recovery while private moderation or safety internals remain appropriately restricted
- Confirm that deletion, replacement, retention, and derived-output behavior match the visible promise; local previews and green unit tests do not prove provider persistence
- Treat unavailable real-device, codec, provider, storage-limit, or long-running processing evidence as `not run`, never as a pass

## Multi-channel service blueprint

- Map each representative journey stage across user actions, visible frontstage responses, backstage operations, external dependencies, responsible roles, and evidence of completion
- Exercise handoffs among every promised channel that actually exists — for example web, email, text message, support, kiosk, device, printed material, or an in-person step
- Verify that identifiers, state, deadlines, permissions, and recovery instructions remain coherent when a person leaves one channel and resumes in another
- Distinguish a request being accepted from queued, delivered, processed, acknowledged, and completed; a local success screen does not prove a downstream channel worked
- Test interruption, retry, duplicate delivery, delayed delivery, stale instructions, conflicting updates, escalation, and a channel becoming unavailable
- Identify who may view, change, approve, reverse, or communicate each state; do not infer operational authority from a visible control
- Compare terminology, accessibility, localization, privacy disclosures, and consequence language across channels without forcing every channel into identical presentation
- Separate product evidence from provider, staff, device, venue, legal, or physical-operation proof, and record unavailable external checks as `not run`

## Marketing, landing, or static content

- Audience/outcome clarity and primary conversion path
- Navigation, anchor/deep-link behavior, forms, and external destinations
- Content credibility, proof provenance, mobile reading, and reduced motion
- Image/media loading, layout stability, and print/share behavior when relevant
- Avoid inventing application-state requirements the page does not need

## Ceremonial, shared display, or physical print

- Classify each output as close-interaction, shared presentation, printed sign, or invitation-like artifact before applying size and density rules
- Record intended audience, physical or pixel size, likely viewing distance, orientation, lighting, trim, and safe area
- Preserve the subject or event identity as the dominant ceremonial layer without letting ornament obscure names, state, instructions, or participation cues
- Verify venue-screen and projector content at native presentation sizes; separate audience-facing content from operator-only chrome
- Verify printed output at intended paper dimensions, including trim, safe area, contrast, QR prominence, and legibility without editor zoom
- Stress short, long, compound, and localized names plus real event dates and venues; inspect line boxes against adjacent media and ornaments
- Check the handoff between ceremonial and operational surfaces: the gallery or sign may invite, while the upload, recovery, or setup flow must remain literal and task-efficient
- Treat unavailable physical-distance, lighting, printer, or device evidence as `not run`, never as a pass

## Hybrid or unknown product

Start with the universal module. Derive three to five tasks from visible behavior, supplied intent, and source structure. Add modules only when the interface exposes that application shape. Record uncertain classification as an inference and keep the coverage ledger explicit.
