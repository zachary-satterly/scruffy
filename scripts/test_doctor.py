#!/usr/bin/env python3
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from doctor import diagnose, REQUIRED


class DoctorTests(unittest.TestCase):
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
