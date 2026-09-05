# Product brief

Scruffy helps a developer inspect an AI-assisted web app before release, decide
which observed problems deserve repairs, and verify the approved changes.

Initial user: a developer shipping a functioning application without a dedicated
QA or design reviewer. A client or product owner may make the repair decisions.
This audience is a hypothesis to test through recruitment, not established demand.

The primary task is one important user flow, including recovery or persistence.
Success means the reviewer understands an evidenced problem, a developer receives
an exact approved work list, and verification establishes the promised behavior.
A clean review with no supported defect is also a legitimate outcome.

The intended distinction is continuity from observation to verified repair.
More findings, a larger corpus, or elaborate reports do not independently add value.
Comparative superiority, improved release quality, and user retention remain unproven.

## Boundaries

Scruffy judges observable output, not authorship. It preserves legitimate product
identity. It does not certify accessibility or security, infer runtime performance
from source size, or turn unavailable evidence into success. Its verifier runs local
code under the caller's permissions and is not a sandbox.

No accounts, billing, hosted backend, or new dashboard framework is needed for the
initial learning loop. Support one dependable host/browser path before expanding.
The audit, approval, implementation, verification, and publication states remain distinct.

## System

```mermaid
flowchart LR
  T[Target and task] --> O[Observed behavior]
  O --> C[Candidate problem]
  C --> E{Supported by evidence?}
  E -->|No| U[Clear or leave unverified]
  E -->|Yes| F[Finding and acceptance checks]
  F --> D[Human decision]
  D -->|Approved with write authority| R[Scoped repair]
  R --> V[Execute verification]
  V --> A[Re-audit and preserve history]
  A --> D
```

## First-use and return tasks

- Check installation with `scripts/doctor.py`; verify the host's live browser
  separately by operating a control. Command discovery does not prove host readiness.
- Review a representative task, inspect the evidence, and decide on a bounded change.
- Preview and transfer approved work, then inspect the verification outcome.
- Return after a meaningful application change to review new and reopened issues.

Use the product plan's completion gates. Do not assign calendar windows or labor
estimates without Zach's request. Recruit independent users to test these assumptions.
