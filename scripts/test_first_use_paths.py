#!/usr/bin/env python3
"""Regressions reproduced by the neutral clean-install walkthrough."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

class FirstUsePaths(unittest.TestCase):
    def test_external_bundle_default_receipt_stays_beside_registry(self):
        with tempfile.TemporaryDirectory() as folder:
            bundle=Path(folder)
            for name in ('findings.json','decisions.json'):
                shutil.copyfile(ROOT/'mop/fixtures/sample-audit'/name,bundle/name)
            result=subprocess.run([sys.executable,str(ROOT/'scripts/verify_fixes.py'),str(bundle/'findings.json'),'--decisions',str(bundle/'decisions.json')],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            receipt=json.loads((bundle/'verification.json').read_text())
            self.assertTrue(receipt)

    def test_directory_dashboard_destination_refuses_before_preparation_writes(self):
        with tempfile.TemporaryDirectory() as folder:
            bundle=Path(folder)/'bundle'
            shutil.copytree(ROOT/'mop/fixtures/sample-audit',bundle)
            before={str(p.relative_to(bundle)):p.read_bytes() for p in bundle.rglob('*') if p.is_file()}
            result=subprocess.run([sys.executable,str(ROOT/'mop/scripts/mop_run.py'),str(bundle),'--out',str(bundle)],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('HTML file',result.stderr)
            self.assertNotIn('Traceback',result.stderr)
            after={str(p.relative_to(bundle)):p.read_bytes() for p in bundle.rglob('*') if p.is_file()}
            self.assertEqual(before,after)

if __name__=='__main__':unittest.main()
