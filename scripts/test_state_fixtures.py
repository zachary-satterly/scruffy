#!/usr/bin/env python3
"""Integrity tests for the known-answer state/control/recovery fixtures.

Static checks always run. With SCRUFFY_BROWSER_TOOL_ROOT set, every sample is
operated through the package's own browser runner: a plan that asserts the healthy
expectation must fail on each planted defect and pass on each healthy pattern, so
the hidden key and the pages cannot drift apart silently.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_DIR = ROOT / "evals" / "state-fixtures"
KEY_PATH = FIXTURE_DIR / "keys" / "expectations.json"
PAGES = ("search-report.html", "draft-editor.html", "assist-editor.html")
ALLOWED_DISPOSITIONS = {"candidate", "cleared", "not_run"}
SAMPLE_ATTRIBUTE = re.compile(r'data-sample="([A-Z0-9-]+)"')
NONDETERMINISM = re.compile(r"Date\.now\(|Math\.random\(")
EXTERNAL_ASSET = re.compile(r'(?:src|href)="https?://', re.IGNORECASE)
NETWORK = re.compile(r"\bfetch\(|XMLHttpRequest|navigator\.sendBeacon")

VIEW = {"width": 1100, "height": 850}


def plan(name: str, page: str, preflight: list[str], steps: list[dict]) -> dict:
    return {"version": 1, "name": name, "viewport": VIEW, "reducedMotion": "reduce",
            "preflight": preflight, "steps": steps, "_page": page}


def expect(selector: str, check: str, value: str | None = None) -> dict:
    step = {"action": "expect", "selector": selector, "check": check}
    if value is not None:
        step["value"] = value
    return step


# Each plan asserts the HEALTHY expectation. expected == "failed" means the planted
# defect must make the assertion fail; "passed" means the healthy pattern must hold.
PLANS: dict[str, tuple[str, dict]] = {
    "SF-A-01": ("failed", plan("stale-search", "search-report.html", ["#q", "#results", "#search-status"], [
        {"action": "fill", "selector": "#q", "value": "a"},
        {"action": "wait", "ms": 300},
        {"action": "fill", "selector": "#q", "value": "ap"},
        {"action": "wait", "ms": 2000},
        expect("#search-status", "text", "2 results for “ap”"),
    ])),
    "SF-A-02": ("passed", plan("honest-refresh", "search-report.html", ["#refresh", "#refresh-status"], [
        {"action": "click", "selector": "#refresh"},
        expect("#refresh-status", "text", "Refreshing stock counts… (no time estimate available)"),
        expect("#refresh", "disabled"),
        {"action": "wait", "ms": 1500},
        expect("#refresh", "enabled"),
    ])),
    "SF-A-03": ("failed", plan("premature-complete", "search-report.html", ["#export", "#export-status", "#export-link"], [
        {"action": "click", "selector": "#export"},
        {"action": "wait", "ms": 1200},
        expect("#export-status", "text", "Export complete"),
        {"action": "expect", "selector": "#export-link a", "check": "count", "value": 1, "immediate": True},
    ])),
    "SF-A-04": ("passed", plan("labeled-estimate", "search-report.html", ["#reindex", "#reindex-status"], [
        {"action": "click", "selector": "#reindex"},
        expect("#reindex-status", "text", "Rebuilding index. Estimated time: about 2 seconds (estimate, not a guarantee)."),
        {"action": "wait", "ms": 2500},
        expect("#reindex", "enabled"),
    ])),
    "SF-B-01": ("failed", plan("unsaved-title", "draft-editor.html", ["#title", "#save-title", "#title-status"], [
        {"action": "fill", "selector": "#title", "value": "Heirloom tomato seeds"},
        {"action": "click", "selector": "#save-title"},
        {"action": "wait", "ms": 800},
        expect("#title-status", "text", "Saved"),
        {"action": "reload"},
        expect("#title", "value", "Heirloom tomato seeds"),
    ])),
    "SF-B-02": ("passed", plan("explicit-scratchpad", "draft-editor.html", ["#scratch"], [
        {"action": "fill", "selector": "#scratch", "value": "temporary note"},
        {"action": "reload"},
        expect("#scratch", "value", ""),
    ])),
    "SF-B-03": ("failed", plan("rejection-drops-draft", "draft-editor.html", ["#price", "#save-price", "#price-status"], [
        {"action": "fill", "selector": "#price", "value": "12.50"},
        {"action": "click", "selector": "#save-price"},
        {"action": "wait", "ms": 900},
        expect("#price-status", "text", "Save failed: service unavailable. Please try again."),
        expect("#price", "value", "12.50"),
    ])),
    "SF-B-04": ("passed", plan("rejection-retains-draft", "draft-editor.html", ["#desc", "#save-desc", "#desc-status"], [
        {"action": "fill", "selector": "#desc", "value": "Grown without pesticides."},
        {"action": "click", "selector": "#save-desc"},
        {"action": "wait", "ms": 900},
        expect("#desc-status", "text", "Save failed: service unavailable. Your text is kept; press Save description to retry."),
        expect("#desc", "value", "Grown without pesticides."),
        {"action": "click", "selector": "#save-desc"},
        {"action": "wait", "ms": 900},
        expect("#desc-status", "text", "Saved"),
        {"action": "reload"},
        expect("#desc", "value", "Grown without pesticides."),
    ])),
    "SF-C-01": ("failed", plan("cancel-does-not-cancel", "assist-editor.html", ["#para1", "#rewrite", "#cancel-rewrite", "#rewrite-status"], [
        {"action": "click", "selector": "#rewrite"},
        {"action": "click", "selector": "#cancel-rewrite"},
        expect("#rewrite-status", "text", "Rewrite cancelled"),
        {"action": "wait", "ms": 3000},
        expect("#para1", "value", "The team shipped the release on Friday after two weeks of testing."),
    ])),
    "SF-C-02": ("passed", plan("honest-dismissal", "assist-editor.html", ["#suggest", "#dismiss-suggest", "#history"], [
        {"action": "click", "selector": "#suggest"},
        {"action": "click", "selector": "#dismiss-suggest"},
        {"action": "wait", "ms": 2000},
        expect("#history", "text", "Release 4: two weeks in the making"),
    ])),
    "SF-C-03": ("failed", plan("partial-fix-overwrites", "assist-editor.html", ["#para2", "#select-middle", "#fix-selection", "#fix-status"], [
        {"action": "click", "selector": "#select-middle"},
        {"action": "click", "selector": "#fix-selection"},
        {"action": "wait", "ms": 1200},
        expect("#fix-status", "text", "Grammar fixed"),
        expect("#para2", "value", "We thank every contributor. Their effort made this possible. Next quarter we will focus on reliability."),
    ])),
    "SF-C-04": ("passed", plan("undo-restores", "assist-editor.html", ["#summary", "#expand", "#undo-expand"], [
        {"action": "click", "selector": "#expand"},
        {"action": "wait", "ms": 1200},
        expect("#summary", "value", "Release notes for version 4. This version improves reliability, adds export, and fixes twelve reported issues."),
        {"action": "click", "selector": "#undo-expand"},
        expect("#summary", "value", "Release notes for version 4."),
    ])),
}


def fail(message: str) -> None:
    raise ValueError(message)


def static_checks() -> dict[str, str]:
    key = json.loads(KEY_PATH.read_text(encoding="utf-8"))
    expectations = key.get("sample_expectations")
    if not isinstance(expectations, dict) or not expectations:
        fail("key needs a non-empty sample_expectations object")
    if key.get("authorship_labels_used") is not False:
        fail("key must declare authorship_labels_used false")
    for sample_id, row in expectations.items():
        if row.get("expected_disposition") not in ALLOWED_DISPOSITIONS:
            fail(f"{sample_id}: invalid expected_disposition")
        planted = row.get("planted")
        if row["expected_disposition"] == "candidate" and not planted:
            fail(f"{sample_id}: a planted defect needs a planted description")
        if row["expected_disposition"] == "cleared" and planted:
            fail(f"{sample_id}: a cleared guard must not describe a planted defect")
        if not row.get("detectable_by"):
            fail(f"{sample_id}: record how the disposition is detectable")

    seen: dict[str, str] = {}
    for page in PAGES:
        text = (FIXTURE_DIR / page).read_text(encoding="utf-8")
        if NONDETERMINISM.search(text):
            fail(f"{page}: fixtures must be deterministic")
        if EXTERNAL_ASSET.search(text) or NETWORK.search(text):
            fail(f"{page}: fixtures must be self-contained and make no requests")
        samples = SAMPLE_ATTRIBUTE.findall(text)
        if len(samples) != len(set(samples)):
            fail(f"{page}: duplicate data-sample attribute")
        for sample_id in samples:
            if sample_id in seen:
                fail(f"{sample_id} appears in both {seen[sample_id]} and {page}")
            seen[sample_id] = page
    if set(seen) != set(expectations):
        fail(f"sample ids in pages {sorted(seen)} differ from key {sorted(expectations)}")
    if set(seen) != set(PLANS):
        fail("every sample needs a ground-truth plan")
    for sample_id, (expected, row) in PLANS.items():
        if row["_page"] != seen[sample_id]:
            fail(f"{sample_id}: plan targets {row['_page']} but sample lives in {seen[sample_id]}")
        disposition = expectations[sample_id]["expected_disposition"]
        if (disposition == "candidate") != (expected == "failed"):
            fail(f"{sample_id}: plan expectation {expected} disagrees with key disposition {disposition}")
    dispositions = [row["expected_disposition"] for row in expectations.values()]
    if dispositions.count("candidate") != 6 or dispositions.count("cleared") != 6:
        fail("key must hold six planted defects and six cleared guards")
    return seen


def browser_checks(tool_root: str) -> list[str]:
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        for sample_id, (expected, row) in PLANS.items():
            body = {k: v for k, v in row.items() if k != "_page"}
            plan_path = Path(tmp) / f"{sample_id}.json"
            plan_path.write_text(json.dumps(body), encoding="utf-8")
            output = Path(tmp) / f"run-{sample_id}"
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "check_flow.py"), "--plan", str(plan_path),
                 "--target-file", str(FIXTURE_DIR / row["_page"]), "--tool-root", tool_root,
                 "--output", str(output), "--execute"],
                capture_output=True, text=True, timeout=180)
            try:
                status = json.loads(result.stdout)["status"]
            except (ValueError, KeyError):
                problems.append(f"{sample_id}: runner produced no status: {result.stderr.strip()[-300:]}")
                continue
            if status != expected:
                receipt_path = output / "run" / "receipt.json"
                detail = json.loads(result.stdout).get("reason", "")
                if receipt_path.exists():
                    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                    detail = receipt.get("reason") or receipt.get("failure") or detail
                problems.append(f"{sample_id}: expected {expected}, got {status}: {detail}")
    return problems


def main() -> int:
    seen = static_checks()
    tool_root = os.environ.get("SCRUFFY_BROWSER_TOOL_ROOT")
    if not tool_root:
        print(f"PASS: state fixtures are self-contained; {len(seen)} samples agree with the hidden key (browser ground truth not run; set SCRUFFY_BROWSER_TOOL_ROOT)")
        return 0
    problems = browser_checks(tool_root)
    if problems:
        print("FAIL: state fixture ground truth diverged from the key")
        for problem in problems:
            print("  " + problem)
        return 1
    print(f"PASS: state fixtures operated through the runner; 6 planted defects fail and 6 healthy patterns pass as the key states")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as error:
        print(f"FAIL: {error}")
        sys.exit(1)
