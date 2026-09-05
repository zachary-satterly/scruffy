# Comparative audit study

`scripts/comparison_study.py` coordinates externally executed audit trials. It does
not invoke a model, fetch a target, operate a browser, prove isolation, or judge a
finding. Keep study directories and participant evidence outside this repository.

The existing review-routing evaluator tests routing, and the smoke evaluator tests
harness behavior. Neither substitutes for a comparison of discovery on applications.

## Prepare

Create a JSON configuration with this shape, replacing every example value with
the declared study configuration. Relative input paths resolve beside the config.
Each snapshot is an immutable file or archive of the target; it is hashed, never
extracted or executed by the coordinator. A URL alone is not a target snapshot.

```json
{
  "schema_version": "1.0",
  "evidence_class": "public_development",
  "model": "exact model identifier",
  "runtime": "host name",
  "runtime_version": "exact runtime version",
  "tool_policy": "identical permitted tools and target access for all conditions",
  "budget_policy": "identical declared ceiling and stopping rule",
  "repetitions": 2,
  "conditions": [
    {"id": "baseline", "pin": "prompt version", "instructions": "baseline.txt"},
    {"id": "scruffy", "pin": "exact commit", "instructions": "scruffy.txt"}
  ],
  "targets": [
    {"id": "application-a", "url": "http://localhost:8000/", "task": "Complete the primary task and recover from an error", "stratum": "development", "snapshot": "application-a.tar"}
  ]
}
```

```sh
python3 scripts/comparison_study.py prepare /absolute/path/config.json /absolute/path/new-study
```

Preparation refuses an existing output directory. It freezes config, input hashes,
trial nonces, and prompt hashes; randomizes trial order; and creates separate packets,
results, and evidence directories. A failed write leaves an incomplete directory
instead of a falsely complete study. Use a new destination on retry.

The operator retains `manifest.json`. Give each candidate only its packet, pinned
tool instructions, target, and isolated output location. Use the same model, host,
tools, task, target snapshot, and budget policy in all conditions. The coordinator
records these declarations but cannot enforce the external runtime.

Add a competitor only after pinning its version and using its documented invocation.
Do not force competitor output into Scruffy's finding schema. Do not pass answer keys,
other outputs, or adjudication records to a candidate. Once a target informs a fix,
it is development material for that version rather than holdout evidence.

## Independent adjudication

Freeze the rubric before trials. Two human reviewers assess anonymized raw outputs
and operated evidence separately, then preserve their original ratings, disagreements,
and adjudicated result. Distinct ID strings are not proof of distinct independent people.

A supported finding has reproducible evidence and a demonstrated consequence. A
consequential finding materially prevents or burdens the declared task, causes lost
state or wrong output, or excludes a user from the task. Cosmetic preference alone
does not qualify. Deduplicate common underlying defects before counting; preserve
the original output and mapping. Record justified new defects missing from the initial
key and apply key amendments across all conditions.

Report false positives on healthy controls separately. Known-defect recall requires
a complete declared denominator; open-ended real applications do not provide it.
Evaluate repairs separately with independent acceptance criteria and neighboring
invariants. This first coordinator does not compute repair metrics or recall.

## Record results

Write one `results/<trial-id>.json` for each trial. Bind it to the manifest hash and
nonce. Copy raw output and adjudication into `evidence/`; record SHA-256 hashes.
Do not modify evidence to make a result pass. Example shape:

```json
{
  "trial_id": "trial-0001",
  "nonce": "copy from manifest",
  "manifest_sha256": "copy from manifest",
  "status": "completed",
  "session_id": "actual unique external session identifier",
  "reviewer_ids": ["reviewer-a", "reviewer-b"],
  "finding_count": 0,
  "supported_count": 0,
  "consequential_count": 0,
  "elapsed_seconds": null,
  "review_seconds": null,
  "cost_usd": null,
  "raw_output": {"path": "evidence/raw.txt", "sha256": "actual hash"},
  "adjudication": {"path": "evidence/review.json", "sha256": "actual hash"}
}
```

The zero counts above illustrate syntax, not a result to copy. Unknown measurements
are null, never zero. A failed or unexecuted trial carries the binding fields,
`status: failed` or `status: not_run`, and a nonempty `reason`. A missing result is
reported as missing. Record infrastructure failures instead of excluding them.

```sh
python3 scripts/comparison_study.py report /absolute/path/study
```

An incomplete study has `comparison: null`. A complete study reports per-target
means, finding precision, and paired differences against the first condition.
Zero findings means undefined precision, not perfect precision. Unknown time/cost
remains null. Targets are the comparison units; repeated runs are not independent
applications. Results are descriptive, with no confidence intervals or superiority
verdict. Hash checks establish artifact consistency, not factual truth or blindness.

## Execution gates

Before the development pilot: resolve version pins and host identity, establish
runtime isolation, validate reviewer availability, and estimate compute expense from
an authorized small trial. Before the final comparison: freeze the candidate and
protocol, choose separate targets, and confirm adjudication independence. Do not call
the coordinator's synthetic tests a pilot study or customer evidence.
