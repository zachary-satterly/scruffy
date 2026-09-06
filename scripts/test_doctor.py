#!/usr/bin/env python3
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from doctor import diagnose, reusable_tools, REQUIRED


class DoctorTests(unittest.TestCase):
    def test_declared_tools_are_metadata_only_and_never_executed(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); package=root/'node_modules/playwright';package.mkdir(parents=True)
            (package/'package.json').write_text(json.dumps({'name':'playwright','version':'1.2.3','main':'index.js'}))
            (package/'index.js').write_text('throw new Error("must not execute")')
            before=sorted(str(p.relative_to(root)) for p in root.rglob('*'))
            rows=reusable_tools([root])
            self.assertEqual(rows[0]['status'],'metadata_found')
            self.assertEqual(rows[0]['execution'],'not_run')
            self.assertEqual(rows[0]['version'],'1.2.3')
            self.assertEqual(rows[1]['status'],'not_found')
            self.assertEqual(rows,reusable_tools([root/'node_modules']))
            self.assertEqual(before,sorted(str(p.relative_to(root)) for p in root.rglob('*')))

    def test_bad_tool_metadata_and_undeclared_roots_are_not_capabilities(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); package=root/'node_modules/axe-core';package.mkdir(parents=True)
            for value in ['[]', '{broken', '{"name":"other","version":"1"}']:
                (package/'package.json').write_text(value)
                self.assertEqual(reusable_tools([root])[-1]['status'],'unreadable_or_invalid')
            self.assertEqual(reusable_tools([]),[])
            self.assertTrue(all(r['status']=='not_found' for r in reusable_tools([root/'absent'])))
            self.assertFalse((root/'absent').exists())

    def fixture(self, root):
        for name in REQUIRED:
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(json.dumps({'version':'test'}) if name.endswith('.json') else 'fixture')

    def test_missing_package_fails_without_creating_output(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw)
            report=diagnose(root,root/'not-created')
            self.assertEqual(report['status'],'blocked')
            self.assertFalse((root/'not-created').exists())

    def test_valid_package_does_not_claim_audit_or_browser_readiness(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw);self.fixture(root)
            with patch('doctor.shutil.which',return_value=None):
                report=diagnose(root,root/'out')
            self.assertEqual(report['status'],'installation_checked')
            self.assertEqual(next(c for c in report['checks'] if c['name']=='Live browser operation')['status'],'not_run')
            self.assertFalse((root/'out').exists())

    def test_malformed_metadata_and_file_output_are_blocked(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw);self.fixture(root)
            (root/'schema/taxonomy.json').write_text('[]')
            report=diagnose(root,root/'SKILL.md')
            blocked=[c['name'] for c in report['checks'] if c['status']=='blocked']
            self.assertIn('Package metadata',blocked)
            self.assertIn('Output directory',blocked)


if __name__ == '__main__':
    unittest.main()
