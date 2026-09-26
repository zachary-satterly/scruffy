# Reuse the project's test boundary

Read this only when authentication, services or existing end-to-end tests make a
standalone HTML plan insufficient. Avoid rebuilding a general app harness.

1. Inspect the relevant test and startup configuration before executing them.
   Identify seeding, data directories, database URLs, credential loading, provider
   calls and cleanup. Do not print environment files or copy a user's browser state.
2. Reuse a project-owned disposable account/seed and isolated persistence store.
   Prefer a fresh output/config directory and explicit local origin. Merely using
   localhost does not isolate a server that points at a shared database.
3. Reuse its browser/test dependencies. Do not install browsers, migrate databases
   or start external services as an incidental diagnostic. Start only the required
   local process, retain its identity, and stop that process after the check.
4. Add the smallest relevant observation around the existing flow. Record the
   promise, source revision/working changes, synthetic input, adverse transition,
   expected outcome and unaffected neighbor. Keep the check for unchanged reruns.

## Choose the evidence boundary

| Fixture | Establishes | Does not establish |
|---|---|---|
| A held/rejected JSON response in the browser | UI behavior under a pending, reordered or failed request | Real provider latency, cancellation or backend rollback |
| Actual local persistence failure followed by retry | The exercised local write/rollback path and visible recovery | Hosted database behavior or power-loss safety |
| Reload in the same browser | Restoration in that browser/account context | A server write if browser-only storage can explain it |
| Fresh authenticated browser reading the same record | Cross-context visibility for that test account | Cross-device/mobile behavior, server restart or backup durability |
| A fake worker honoring cancellation | UI behavior under that worker contract | Cancellation in the real provider |

When using a controlled reply, wait for a visible completion/settled marker before
asserting that a late response was ignored. An immediate screenshot can pass
before the harmful callback runs. If no reliable completion signal exists, use
the project's request/event instrumentation and state the remaining uncertainty.

Save the project's reusable launch/seed/test command with the local evidence so
the next review does not repeat discovery. Keep private adapters and local paths
outside Scruffy's distributable package. A missing safe seed is **blocked setup**,
not an app defect. When setup is blocked, still return the precise unrun check.
