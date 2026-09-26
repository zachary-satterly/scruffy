#!/usr/bin/env python3
"""Exercise the first-run CLI and clean-package entrypoints, including blocked setup."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import test_compile_browser_check as fixtures

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node unavailable')
class FlowTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ProposalTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.target = self.root / 'target.html'
        self.target.write_text(self.fixture.html)
        self.proposal = self.root / 'proposal.json'
        self.proposal.write_text(json.dumps(self.fixture.proposal))

    def call(self, name, extra=(), compiled=None, target=None):
        command = [sys.executable, str(ROOT / 'scripts/check_flow.py'),
                   '--target-file', str(target or self.target), '--output', str(self.root / name)]
        if compiled:
            command += ['--compiled', str(compiled)]
        else:
            command += ['--proposal', str(self.proposal), '--source-root', str(self.root)]
        return subprocess.run(command + list(extra), capture_output=True, text=True, timeout=35)

    def test_first_run_is_validated_not_executed_and_rerun_keeps_plan(self):
        result = self.call('first')
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        summary = json.loads(result.stdout)
        self.assertEqual(summary['status'], 'not_run')
        self.assertFalse((self.root / 'first/run').exists())
        compiled = self.root / 'first'
        before = (compiled / 'plan.json').read_bytes()
        result = self.call('second', compiled=compiled)
        self.assertEqual(json.loads(result.stdout)['status'], 'not_run')
        self.assertEqual(before, (compiled / 'plan.json').read_bytes())
        self.assertEqual(self.call('first').returncode, 2)
        self.assertEqual(before, (compiled / 'plan.json').read_bytes())

    def test_bad_requirement_and_missing_tooling_cannot_pass(self):
        p = copy.deepcopy(self.fixture.proposal)
        p['expectation']['support'] = ['observation']
        self.proposal.write_text(json.dumps(p))
        result = self.call('unsupported')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stderr)['status'], 'blocked')
        self.assertFalse((self.root / 'unsupported').exists())
        self.proposal.write_text(json.dumps(self.fixture.proposal))
        result = self.call('missing-tools', ['--execute', '--tool-root', str(self.root / 'absent')])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['status'], 'blocked')
        receipt = json.loads((self.root / 'missing-tools/run/receipt.json').read_text())
        self.assertEqual(receipt['steps'], [])

    def test_tampered_compiled_plan_is_blocked(self):
        self.assertEqual(self.call('first').returncode, 0)
        compiled = self.root / 'first'
        plan = json.loads((compiled / 'plan.json').read_text())
        plan['name'] = 'Changed'
        (compiled / 'plan.json').write_text(json.dumps(plan))
        result = self.call('tampered', compiled=compiled)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['status'], 'blocked')
        self.assertFalse((self.root / 'tampered/run').exists())

    @unittest.skipUnless(os.environ.get('SCRUFFY_BROWSER_TOOL_ROOT'), 'Explicit browser tool root required')
    def test_wrapper_preserves_failure_fix_and_recovery_receipts(self):
        tools = ['--execute', '--tool-root', os.environ['SCRUFFY_BROWSER_TOOL_ROOT']]
        if os.environ.get('SCRUFFY_BROWSER_CHANNEL'):
            tools += ['--channel', os.environ['SCRUFFY_BROWSER_CHANNEL']]
        self.assertEqual(self.call('compiled').returncode, 0)
        compiled = self.root / 'compiled'
        broken = self.fixture.html.replace("localStorage.setItem('draft',draft.value);", '')
        hashes = []
        for name, html, expected, code in [('before', broken, 'failed', 1),
                                          ('after', self.fixture.html, 'passed', 0)]:
            self.target.write_text(html)
            result = self.call(name, tools, compiled)
            self.assertEqual(result.returncode, code, result.stderr + result.stdout)
            self.assertEqual(json.loads(result.stdout)['status'], expected)
            if expected == 'failed':
                assertion = json.loads(result.stdout)['failed_step']['assertion']
                self.assertEqual(assertion['expected']['value'], 'New title')
                self.assertEqual(assertion['observed']['value'], '')
            receipt = json.loads((self.root / name / 'run/receipt.json').read_text())
            hashes.append(receipt['plan_sha256'])
        self.assertEqual(len(set(hashes)), 1)
        p = copy.deepcopy(self.fixture.proposal)
        p['scenario'].update(kind='failure-recovery', failure=dict(activate='reject', error_status='Not saved', support=['requirements']))
        self.proposal.write_text(json.dumps(p))
        result = self.call('recovery', tools)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(json.loads(result.stdout)['status'], 'passed')


class PackageTests(unittest.TestCase):
    def test_relocated_complete_package_and_both_discovery_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            checkout = base / 'package'
            shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns('.git', '__pycache__', '.DS_Store'))
            personal = base / 'skills/scruffy'
            personal.parent.mkdir()
            personal.symlink_to(checkout, target_is_directory=True)
            self.assertTrue((personal / 'SKILL.md').is_file())
            adapter = checkout / 'skills/scruffy/SKILL.md'
            self.assertEqual((adapter.parent / '../../SKILL.md').resolve(), (checkout / 'SKILL.md').resolve())
            for command in [('scripts/validate_skill.py',), ('scripts/check_flow.py', '--help'), ('scripts/demo_flow.py', '--help')]:
                result = subprocess.run([sys.executable, *command], cwd=checkout, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            description = (checkout / 'SKILL.md').read_text().split('---')[1]
            self.assertEqual(description, adapter.read_text().split('---')[1])
            for trigger in ('state', 'control', 'retry'):
                self.assertIn(trigger, description)
            self.assertNotIn('Audit or redesign', description)


if __name__ == '__main__':
    unittest.main()
