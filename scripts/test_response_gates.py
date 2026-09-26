#!/usr/bin/env python3
"""Exercise controlled replies against actual asynchronous UI callbacks."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('node'), 'Node unavailable')
class ResponseGates(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='scruffy-gates-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.target = self.root / 'app.html'
        self.source = (ROOT / 'examples/async-workbench.html').read_text()
        self.target.write_text(self.source)
        self.plan = json.loads((ROOT / 'evals/browser-plans/latest-result.json').read_text())

    def run_plan(self, plan, name, execute=False):
        file = self.root / f'{name}.json'
        file.write_text(json.dumps(plan))
        argv = [sys.executable, str(ROOT / 'scripts/check_flow.py'), '--plan', str(file),
                '--target-file', str(self.target), '--output', str(self.root / name)]
        if execute:
            argv += ['--execute', '--tool-root', os.environ['SCRUFFY_BROWSER_TOOL_ROOT']]
            if os.environ.get('SCRUFFY_BROWSER_CHANNEL'):
                argv += ['--channel', os.environ['SCRUFFY_BROWSER_CHANNEL']]
        return subprocess.run(argv, capture_output=True, text=True, timeout=35)

    def test_plan_entrypoint_retains_exact_plan_without_execution(self):
        result = self.run_plan(self.plan, 'dry')
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(json.loads(result.stdout)['status'], 'not_run')
        self.assertEqual((self.root / 'dry.json').read_bytes(), (self.root / 'dry/plan.json').read_bytes())
        self.assertFalse((self.root / 'dry/run').exists())
        again = self.run_plan(self.plan, 'dry')
        self.assertEqual(again.returncode, 2)

    def test_ambiguous_external_and_unbounded_gates_are_refused(self):
        invalid = []
        for value in ['https://example.com/api', '//example.com', '/api?token=x', '/api/../preview', '/api#part', '/api\\preview', '/api/*']:
            plan = copy.deepcopy(self.plan);plan['steps'][0]['path'] = value;invalid.append(plan)
        for field, value in [('method', 'CONNECT'), ('id', '../gate')]:
            plan = copy.deepcopy(self.plan);plan['steps'][0][field] = value;invalid.append(plan)
        plan = copy.deepcopy(self.plan);plan['steps'].insert(1, dict(plan['steps'][0], id='another'));invalid.append(plan)
        plan = copy.deepcopy(self.plan);plan['steps'].append(copy.deepcopy(plan['steps'][7]));invalid.append(plan)
        plan = copy.deepcopy(self.plan);plan['steps'][7]['request'] = 8;invalid.append(plan)
        plan = copy.deepcopy(self.plan);plan['steps'][7]['body'] = 'not json';invalid.append(plan)
        plan = copy.deepcopy(self.plan);plan['steps'] = [plan['steps'][0],plan['steps'][6]];invalid.append(plan)
        for index, plan in enumerate(invalid):
            with self.subTest(index=index):
                result = self.run_plan(plan, f'invalid-{index}')
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertFalse((self.root / f'invalid-{index}/run').exists())

    @unittest.skipUnless(os.environ.get('SCRUFFY_BROWSER_TOOL_ROOT'), 'Browser integration not run; set explicit tool root')
    def test_real_callbacks_failure_repair_reintroduction_and_healthy_guards(self):
        mutations = {
            'latest-result': self.source.replace("if(id===active){el('preview')", "if(true){el('preview')"),
            'dismiss-late-result': self.source.replace("el('dismiss').onclick=()=>{active++;", "el('dismiss').onclick=()=>{"),
        }
        for case, broken in mutations.items():
            plan = json.loads((ROOT / f'evals/browser-plans/{case}.json').read_text())
            hashes = []
            for version, source, expected in [('broken', broken, 'failed'), ('repaired', self.source, 'passed'), ('reintroduced', broken, 'failed')]:
                with self.subTest(case=case, version=version):
                    self.target.write_text(source)
                    name = f'{case}-{version}'
                    result = self.run_plan(plan, name, True)
                    receipt = json.loads((self.root / name / 'run/receipt.json').read_text())
                    self.assertEqual(receipt['status'], expected, result.stdout + result.stderr)
                    self.assertEqual(result.returncode, 0 if expected == 'passed' else 1)
                    hashes.append(receipt['plan_sha256'])
                    self.assertEqual(receipt['response_gates'][0]['fulfilled'], [1, 0] if case == 'latest-result' else [0])
                    if expected == 'failed':
                        failed = next(s for s in receipt['steps'] if s['result'] == 'failed')
                        self.assertNotEqual(failed['assertion']['expected'], failed['assertion']['observed'])
            self.assertEqual(len(set(hashes)), 1, 'Repair checks must remain unchanged')
        self.target.write_text(self.source)
        plan = json.loads((ROOT / 'evals/browser-plans/preview-recovery.json').read_text())
        result = self.run_plan(plan, 'healthy-recovery', True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
