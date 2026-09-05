# Independent-user study kit

Status: ready for participant selection and invitation review. No recruitment,
consent, sessions, endorsements, or repeat usage are established by this document.
Store participant records and raw research privately outside the repository.

## Recruitment

Recruit developers with a functioning web application and a meaningful upcoming
change. Include a mix of individual builders and developer–product-owner pairs.
Exclude projects used to tune the evaluated Scruffy version from holdout claims.
Recruitment preference is an initial hypothesis; record declines and reasons.

Invitation draft for Zach to personalize and approve:

> I'm testing Scruffy, an open-source tool for reviewing a web app's actual user
> tasks and checking whether approved repairs work. Would you try it on a change
> you're preparing to ship? I'd like to observe where the setup or findings waste
> your effort, as well as anything useful it catches. You can participate privately;
> I won't publish your application, results, or comments without separate permission.

Follow-up draft after a useful first session:

> You used Scruffy to review [specific task]. When you next change that flow, would
> you run it again without me operating it? I'm testing whether it earns a place in
> your workflow. If you choose another approach, I'd like to understand why.

These drafts are not approved messages. Do not send, submit, or post them until
Zach approves named recipients and the concrete text. Avoid inventing praise or
promising that Scruffy will find an issue.

## Session setup

Record the participant's role, relevant experience, normal review method, exact
Scruffy/model/runtime versions, available tools, and the task they want to complete.
Use participant IDs in analysis. Separate permission to observe from permission
to record, quote, identify the participant, or publish screenshots.

Give the participant the normal installation instructions. Have them choose a real
task and use Scruffy with their ordinary environment. Do not fix their setup silently.
Log every facilitator intervention and classify the run as assisted when one occurs.

## Neutral task script

1. Install or locate Scruffy and determine whether you can review your application.
2. Review the task you chose. Explain what you think Scruffy actually tested.
3. Find the issue you would address first, or explain why no issue warrants a change.
4. Explain the evidence and any uncertainty. Identify a recommendation you would reject.
5. Approve one warranted change if one exists, defer another if appropriate, and
   attach any instruction the developer would need. Never force an approval to meet a metric.
6. Correct a decision and explain whether it was saved.
7. Prepare a handoff. Explain what will happen when you copy it and what remains to do.
8. For a developer–reviewer pair, have the developer restate the exact approved scope
   without hearing the reviewer's explanation. Resolve misunderstandings visibly.
9. Under actual write authority, implement a warranted repair and inspect verification.
10. Locate the result on a later revision or a later meaningful change.

Recovery probes: unavailable evidence, no approved work, rejected import, failed
save, and failed verification. Use isolated research fixtures for forced failures;
do not disrupt participant data or change application settings secretly.

## Observation record

Use one row per task attempt:

| Field | Meaning |
|---|---|
| participant_id / project_id / session_id | Distinct identities; repeat sessions are not new users |
| task / version / environment | Exact scope of the observation |
| outcome | unassisted_success, assisted_success, failed, not_attempted |
| intervention | What the facilitator did, or none |
| error | Wrong decision, lost state, unclear scope, or other observed consequence |
| elapsed_seconds | Measured task duration or unknown; never an assigned estimate |
| finding_disposition | Accepted, rejected, deferred, or none warranted |
| repair_result | verified, failed, manual, not_run |
| evidence_location | Private artifact pointer, with publication permission tracked separately |
| next_change_opportunity | Whether the participant actually had an opportunity to return |
| return_result | unassisted, assisted, declined, no_opportunity, unknown |

Ask afterward: What would you have done without Scruffy? Which result changed your
decision? What did you not trust? Where did you need an explanation? Was the visual
presentation clear and appropriate? Would you choose to use it on your next change?
Keep stated intent separate from observed repeat usage.

## Analysis and gates

Report recruited, attempted, completed, accepted-finding, verified-repair, eligible-
to-return, and actual-return counts with denominators. Separate assistance levels.
Keep healthy no-finding outcomes visible instead of treating them as failed audits.

The initial adoption learning target is five independent builders obtaining a
verified repair, with three returning without an operator. The dashboard's formative
gate is four of five participants completing core decision tasks unassisted and both
handoff pairs transferring exact scope. These are provisional learning gates, not
statistical evidence of broad usability or product-market fit.

Any observed unintended approval, lost decision, or false belief that pending work
was verified blocks the dashboard release until the affected flow is repaired and
retested. Do not hide failures behind average satisfaction or an attractive screenshot.
