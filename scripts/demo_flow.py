#!/usr/bin/env python3
"""Operate disposable save fixtures; prove a failure, repair, and recovery.

Requires existing Playwright and browser binaries. No packages are installed.
Known synthetic cases validate execution, not independent defect discovery.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def plan(recovery=False):
    def expect(selector, check, value):
        return dict(action='expect', selector=selector, check=check, value=value)
    guard = expect('#account', 'text', 'Demo account')
    steps = [expect('#draft', 'value', ''), expect('#status', 'text', 'Ready'), guard,
             dict(action='fill', selector='#draft', value='Trip notes')]
    if recovery:
        steps += [dict(action='click', selector='#reject'), dict(action='click', selector='#save'),
                  expect('#status', 'text', 'Not saved. Your draft is retained. Retry Save.'),
                  expect('#draft', 'value', 'Trip notes'), guard]
    steps += [dict(action='click', selector='#save'), expect('#status', 'text', 'Saved in this browser'),
              dict(action='reload'), expect('#draft', 'value', 'Trip notes'), guard]
    return dict(version=1, name='Synthetic notebook ' + ('recovery' if recovery else 'persistence'),
                viewport=dict(width=900, height=650), reducedMotion='reduce',
                preflight=['#draft', '#status', '#account', '#save', '#reject'], steps=steps)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, required=True)
    parser.add_argument('--channel')
    parser.add_argument('--output', type=Path, required=True, help='Must not already exist.')
    args = parser.parse_args(argv)
    node = shutil.which('node')
    output = args.output.expanduser().resolve()
    try:
        if not node:
            raise ValueError('Node is unavailable')
        output.mkdir(parents=True, exist_ok=False)
        healthy = (ROOT / 'examples/save-recovery.html').read_text()
        write = "localStorage.setItem('scruffy-demo-title', draft.value);"
        if healthy.count(write) != 1:
            raise ValueError('Demo mutation no longer matches fixture')
        (output / 'broken.html').write_text(healthy.replace(write, '// Deliberately removed storage write.'))
        (output / 'repaired.html').write_text(healthy)
        for name, recovery in [('persistence', False), ('recovery', True)]:
            (output / (name + '.json')).write_text(json.dumps(plan(recovery), indent=2) + '\n')
        results = []
        for name, target, check, expected in [('before', 'broken', 'persistence', 'failed'),
                                               ('after', 'repaired', 'persistence', 'passed'),
                                               ('recovery', 'repaired', 'recovery', 'passed')]:
            command = [node, str(ROOT / 'scripts/browser_check.mjs'), '--plan', str(output / (check + '.json')),
                       '--target-file', str(output / (target + '.html')), '--output', str(output / name),
                       '--tool-root', str(args.tool_root.expanduser().resolve()), '--execute']
            if args.channel:
                command += ['--channel', args.channel]
            result = subprocess.run(command, capture_output=True, text=True, timeout=145)
            receipt_path = output / name / 'receipt.json'
            receipt = json.loads(receipt_path.read_text()) if receipt_path.exists() else {}
            status = receipt.get('status', 'blocked')
            matched = status == expected and result.returncode == {'passed': 0, 'failed': 1}[expected]
            results.append(dict(case=name, status=status, expected=expected, matched=matched,
                                receipt=str(receipt_path), plan_sha256=receipt.get('plan_sha256')))
            if not matched:
                break
        verified = (len(results) == 3 and all(row['matched'] for row in results)
                    and results[0]['plan_sha256'] is not None
                    and results[0]['plan_sha256'] == results[1]['plan_sha256'])
        summary = dict(status='demo_verified' if verified else 'demo_incomplete',
                       scope='Known synthetic browser-local fixtures, not independent discovery.', results=results)
        (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        print(json.dumps(summary, indent=2))
        return 0 if verified else 2
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(json.dumps(dict(status='blocked', reason=str(error))), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
