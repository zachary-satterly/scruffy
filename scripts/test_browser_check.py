#!/usr/bin/env python3
"""Plan validation and receipt boundaries; browser integration is explicitly opt-in."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which('node')
PLAN = {'version': 1, 'name': 'Persistent panel check', 'viewport': {'width': 800, 'height': 600},
        'reducedMotion': 'reduce', 'steps': [{'action': 'click', 'selector': '#toggle'},
        {'action': 'expect', 'selector': '#panel', 'check': 'visible'}]}

@unittest.skipUnless(NODE, 'Node unavailable; runner checks not run')
class BrowserCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.target = self.root/'target.html'
        self.target.write_text('<!doctype html><title>Panel</title><button id="toggle" onclick="panel.hidden=false">Open</button><div id="panel" hidden>Ready</div>')

    def run_plan(self, plan=None, *extra):
        target_plan = self.root/'plan.json'
        target_plan.write_text(json.dumps(PLAN if plan is None else plan))
        return subprocess.run([NODE, str(ROOT/'scripts/browser_check.mjs'), '--plan', str(target_plan),
            '--target-file', str(self.target), *extra], text=True, capture_output=True, timeout=35)

    def test_dry_run_never_loads_package_or_writes_receipt(self):
        r = self.run_plan(None, '--tool-root', str(self.root/'missing'), '--output', str(self.root/'out'))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(json.loads(r.stdout)['status'], 'not_run')
        self.assertFalse((self.root/'out').exists())

    def test_no_outcome_unknown_fields_and_weak_assertions_refused(self):
        plans=[]
        p=copy.deepcopy(PLAN);p['steps']=p['steps'][:1];plans.append(p)
        p=copy.deepcopy(PLAN);p['steps'][1]['check']='truthy';plans.append(p)
        p=copy.deepcopy(PLAN);p['steps'][1]['skip']=True;plans.append(p)
        p=copy.deepcopy(PLAN);p['steps'][0]={'action':'evaluate','value':'process.exit(0)'};plans.append(p)
        p=copy.deepcopy(PLAN);p['steps'][0]={'action':'wait','ms':100000};plans.append(p)
        p=copy.deepcopy(PLAN);p['viewport']['width']=100000;plans.append(p)
        p=copy.deepcopy(PLAN);p['steps'][1]['immediate']=False;plans.append(p)
        p=copy.deepcopy(PLAN);p['steps'][1]['immediate']='yes';plans.append(p)
        for p in plans:
            with self.subTest(plan=p):
                r=self.run_plan(p);self.assertEqual(r.returncode,2);self.assertIn('refused',r.stderr)

    def test_setup_failure_preserves_started_provenance_and_reports_blocked(self):
        r=self.run_plan(None,'--execute','--tool-root',str(self.root/'missing'),'--output',str(self.root/'out'))
        self.assertEqual(r.returncode,2,r.stderr)
        receipt=json.loads((self.root/'out/receipt.json').read_text())
        self.assertEqual(receipt['status'],'blocked')
        self.assertEqual(receipt['steps'],[])
        self.assertEqual(receipt['blocked_stage'],'dependency')
        self.assertIn('tool root',receipt['reason'])
        self.assertEqual(len(receipt['plan_sha256']),64)
        self.assertEqual(len(receipt['target']['sha256']),64)
        self.assertIn('started_at',receipt)

    def test_existing_evidence_is_never_overwritten(self):
        output=self.root/'out';output.mkdir();(output/'receipt.json').write_text('previous evidence')
        r=self.run_plan(None,'--execute','--tool-root',str(self.root),'--output',str(output))
        self.assertEqual(r.returncode,2)
        self.assertEqual((output/'receipt.json').read_text(),'previous evidence')

    @unittest.skipUnless(os.environ.get('SCRUFFY_BROWSER_TOOL_ROOT'), 'Browser integration not run; set explicit tool root')
    def test_dashboard_evidence_address_and_feedback(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('dashboard_fixture',ROOT/'evals/browser-plans/build_dashboard_fixture.py')
        fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
        target=fixture.build(self.root/'fixture');self.target.write_text(target.read_text())
        common=['--execute','--tool-root',os.environ['SCRUFFY_BROWSER_TOOL_ROOT']]
        if os.environ.get('SCRUFFY_BROWSER_CHANNEL'):common+=['--channel',os.environ['SCRUFFY_BROWSER_CHANNEL']]
        for name in ['dashboard-context','dashboard-feedback','dashboard-table-keyboard']:
            plan=json.loads((ROOT/f'evals/browser-plans/{name}.json').read_text())
            r=self.run_plan(plan,*common,'--output',str(self.root/name))
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            if name=='dashboard-table-keyboard':
                plan['viewport']['width']=1280
                plan['steps']=[{'action':'expect','selector':'.table-wrap[tabindex="0"]','check':'count','value':0}]
                r=self.run_plan(plan,*common,'--output',str(self.root/'table-desktop-guard'))
                self.assertEqual(r.returncode,0,r.stdout+r.stderr)

    @unittest.skipUnless(os.environ.get('SCRUFFY_BROWSER_TOOL_ROOT'), 'Browser integration not run; set explicit tool root')
    def test_real_browser_pass_fail_reintroduction(self):
        common=['--execute','--tool-root',os.environ['SCRUFFY_BROWSER_TOOL_ROOT']]
        if os.environ.get('SCRUFFY_BROWSER_CHANNEL'):
            common+=['--channel',os.environ['SCRUFFY_BROWSER_CHANNEL']]
        original=self.target.read_text()
        statuses=[]
        for name,source in [('before',original.replace('panel.hidden=false','panel.hidden=true')),('fixed',original),('reintroduced',original.replace('panel.hidden=false','panel.hidden=true'))]:
            self.target.write_text(source)
            r=self.run_plan(None,*common,'--output',str(self.root/name))
            receipt=json.loads((self.root/name/'receipt.json').read_text());statuses.append(receipt['status'])
            self.assertEqual(r.returncode,0 if name=='fixed' else 1,r.stderr)
            self.assertEqual(receipt['attempts'],1)
            self.assertEqual(set(receipt['artifacts']),{'plan.json','before.png','after.png','trace.zip'})
        self.assertEqual(statuses,['failed','passed','failed'])

if __name__=='__main__':unittest.main()
