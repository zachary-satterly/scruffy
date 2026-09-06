#!/usr/bin/env python3
"""Retirement must preserve history without laundering missing evidence."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import validate_sources as subject

class RetirementTests(unittest.TestCase):
    def run_case(self, status, citation, retained=False):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); principles=root/'principles.md';ledger=root/'ledger.md';transcripts=root/'transcripts';transcripts.mkdir()
            principles.write_text('## 1. Example\n'+citation+'\n')
            ledger.write_text(f'| `abcdefghijk` | Example | {status} | none retained | historical |\n')
            if retained:(transcripts/'abcdefghijk_example.md').write_text('fixture')
            output=io.StringIO()
            with patch.multiple(subject,PRINCIPLES=principles,LEDGER=ledger,TRANSCRIPTS=transcripts),patch('sys.argv',['validate_sources','--json','--strict']),contextlib.redirect_stdout(output):
                code=subject.main()
            return code,json.loads(output.getvalue())
    def test_retired_active_citation_fails_even_without_corpus(self):
        code,r=self.run_case('retired','[abcdefghijk 1:20]')
        self.assertEqual(code,1);self.assertIn('RETIRED_CITATION',[x['code'] for x in r['failures']])
    def test_retirement_does_not_erase_history(self):
        code,r=self.run_case('retired','[retired attribution: abcdefghijk 1:20]')
        self.assertEqual(code,0);self.assertEqual(r['retired_ids'],['abcdefghijk']);self.assertEqual(r['cited_ids'],0)
    def test_retained_active_source_remains_valid(self):
        code,r=self.run_case('distilled','[abcdefghijk 1:20]',True)
        self.assertEqual(code,0);self.assertEqual(r['cited_ids'],1);self.assertEqual(r['retired_ids'],[])
    def test_missing_active_source_still_warns(self):
        with tempfile.TemporaryDirectory() as d:
            # Another real corpus entry activates retention checks.
            root=Path(d); (root/'otherabcdef_fixture.md').write_text('fixture')
            with patch.object(subject,'local_transcripts',return_value={'otherabcdef':'fixture'}):
                code,r=self.run_case('distilled','[abcdefghijk 1:20]')
            self.assertEqual(code,1);self.assertIn('EVIDENCE_LOST',[x['code'] for x in r['warnings']])
if __name__=='__main__':unittest.main()
