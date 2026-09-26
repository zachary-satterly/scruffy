---
name: scruffy
description: Verify whether a web interface tells the truth about state and preserves user control. Use for misleading status or progress, stale asynchronous results, lost drafts, save/reload and retry bugs, cancellation, or AI correction that overwrites accepted work. Produces operated evidence and repeatable checks. Not a general redesign, authorship detector, or agent architecture review.
---

# Scruffy Claude plugin adapter

Read and follow [the canonical Scruffy skill](../../SKILL.md) completely before taking task actions. That root file is the sole runtime contract. Resolve its linked references from the repository root. This generated adapter exists only because Claude Code discovers plugin skills under `skills/<name>/`; do not add audit rules here.
