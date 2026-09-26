#!/usr/bin/env python3
"""Regression coverage for the probe front door.

Always: argument validation refuses bad input and dry-run writes nothing.
With SCRUFFY_BROWSER_TOOL_ROOT: probing the state fixtures must raise every
generically reachable planted defect as a candidate, raise no candidate on a
healthy sample, and leave plans that fail on the defect when replayed unchanged.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "evals" / "state-fixtures"
NODE = shutil.which("node")
TOOL_ROOT = os.environ.get("SCRUFFY_BROWSER_TOOL_ROOT")

# SF-C-03 (partial correction overwrites the paragraph) needs a text selection and a
# product-specific expectation; the generic probes do not reach it by design.
EXPECTED_CANDIDATES = {
    "search-report.html": {"SF-A-01", "SF-A-03"},
    "draft-editor.html": {"SF-B-01", "SF-B-03"},
    "assist-editor.html": {"SF-C-01"},
}
HEALTHY = {"SF-A-02", "SF-A-04", "SF-B-02", "SF-B-04", "SF-C-02", "SF-C-04"}


def run_probe(*extra: str, execute: bool = True) -> tuple[subprocess.CompletedProcess, Path]:
    out = Path(tempfile.mkdtemp()) / "probe"
    cmd = [sys.executable, str(ROOT / "scripts" / "probe.py"), "--output", str(out), *extra]
    if execute:
        cmd.append("--execute")
    return subprocess.run(cmd, capture_output=True, text=True, timeout=300), out


@unittest.skipUnless(NODE, "Node unavailable; probe checks not run")
class ProbeArguments(unittest.TestCase):
    def test_dry_run_writes_nothing(self):
        r, out = run_probe("--target-file", str(FIXTURES / "draft-editor.html"), "--tool-root", str(ROOT / "missing"), execute=False)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"], "not_run")
        self.assertFalse(out.exists())

    def test_url_requires_revision_and_output_must_be_fresh(self):
        r, _ = run_probe("--url", "http://127.0.0.1:1/", "--tool-root", str(ROOT), execute=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--url requires --revision", r.stderr)
        existing = Path(tempfile.mkdtemp())
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "probe.py"), "--target-file", str(FIXTURES / "draft-editor.html"),
                            "--tool-root", str(ROOT), "--output", str(existing)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("already exists", r.stderr)

    def test_missing_dependency_is_blocked_not_a_crash(self):
        r, out = run_probe("--target-file", str(FIXTURES / "draft-editor.html"), "--tool-root", str(ROOT / "missing"))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        report = json.loads((out / "probe.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(report["blocked_stage"], "dependency")


@unittest.skipUnless(NODE and TOOL_ROOT, "Browser integration not run; set SCRUFFY_BROWSER_TOOL_ROOT")
class ProbeGroundTruth(unittest.TestCase):
    def test_fixtures(self):
        for page, expected in EXPECTED_CANDIDATES.items():
            with self.subTest(page=page):
                r, out = run_probe("--target-file", str(FIXTURES / page), "--tool-root", TOOL_ROOT, "--json")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                report = json.loads((out / "probe.json").read_text(encoding="utf-8"))
                self.assertEqual(report["status"], "completed")
                candidates = {o["sample"] for o in report["observations"] if o["disposition"] == "candidate"}
                self.assertEqual(candidates, expected)
                self.assertFalse(candidates & HEALTHY)
                self.assertTrue(report["plans"], "every page with candidates must leave a reusable plan")
                for rel in report["plans"]:
                    replay = out.parent / ("replay-" + Path(rel).stem)
                    rr = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_flow.py"), "--plan", str(out / rel), "--target-file", str(FIXTURES / page),
                                         "--tool-root", TOOL_ROOT, "--output", str(replay), "--execute"], capture_output=True, text=True, timeout=180)
                    self.assertEqual(json.loads(rr.stdout)["status"], "failed", f"{rel} must fail on the unrepaired defect")


if __name__ == "__main__":
    unittest.main()
