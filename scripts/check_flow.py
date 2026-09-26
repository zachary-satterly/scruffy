#!/usr/bin/env python3
"""Run a reviewed state/control/recovery plan or compile a save-flow proposal.

Dry-run is the default. --execute opts into operating the supplied target.
No dependencies, browser binaries, server, or target state are installed/reset.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--proposal', type=Path, help='Observed controls and supported expectations; see references/browser-proposals.md.')
    source.add_argument('--compiled', type=Path, help='Existing directory containing plan.json and basis.json; reused unchanged.')
    source.add_argument('--plan', type=Path, help='Reviewed browser plan for state, control or recovery; copied unchanged into output.')
    parser.add_argument('--source-root', type=Path, help='Evidence root; required with --proposal.')
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--target-file', type=Path, help='Self-contained HTML fixture.')
    target.add_argument('--url', help='Running application; execution uses a fresh unauthenticated context.')
    parser.add_argument('--revision', help='Declared source revision; required with --url.')
    parser.add_argument('--output', type=Path, required=True, help='Fresh directory; proposal writes plan.json/basis.json here, execution writes run/.')
    parser.add_argument('--tool-root', type=Path, help='Existing trusted project or node_modules directory with Playwright.')
    parser.add_argument('--channel', help='Existing browser channel, e.g. chrome; otherwise bundled Chromium.')
    parser.add_argument('--execute', action='store_true', help='Operate the target; omission only validates.')
    args = parser.parse_args(argv)
    if args.proposal and not args.source_root:
        parser.error('--proposal requires --source-root')
    if not args.proposal and args.source_root:
        parser.error('--source-root applies only to --proposal')
    if args.url and not args.revision:
        parser.error('--url requires --revision')
    node = shutil.which('node')
    output = args.output.expanduser().resolve()
    if not node or output.exists():
        print(json.dumps(dict(status='blocked', reason='Node is unavailable.' if not node else 'Output directory already exists.')), file=sys.stderr)
        return 2
    try:
        # The compiler atomically reserves its output. Reruns reserve their own directory.
        if not args.proposal:
            output.mkdir(parents=True, exist_ok=False)
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
        compiled = args.compiled.expanduser().resolve() if args.compiled else output
        if args.plan:
            shutil.copyfile(args.plan.expanduser().resolve(), output / 'plan.json')
        if args.proposal:
            result = subprocess.run([node, str(ROOT / 'scripts/compile_browser_check.mjs'),
                                     '--proposal', str(args.proposal.expanduser().resolve()),
                                     '--source-root', str(args.source_root.expanduser().resolve()),
                                     '--output', str(compiled)], capture_output=True, text=True, timeout=20)
            if result.returncode:
                print(json.dumps(dict(status='blocked', stage='compile', detail=result.stderr.strip())), file=sys.stderr)
                return 2
        command = [node, str(ROOT / 'scripts/browser_check.mjs'), '--plan', str(compiled / 'plan.json'),
                   '--output', str(output / 'run')]
        if not args.plan:
            command += ['--basis', str(compiled / 'basis.json')]
        if args.target_file:
            command += ['--target-file', str(args.target_file.expanduser().resolve())]
        else:
            command += ['--url', args.url, '--revision', args.revision]
        if args.tool_root:
            command += ['--tool-root', str(args.tool_root.expanduser().resolve())]
        if args.channel:
            command += ['--channel', args.channel]
        if args.execute:
            command += ['--execute']
        result = subprocess.run(command, capture_output=True, text=True, timeout=145)
        receipt_path = output / 'run' / 'receipt.json'
        if args.execute and receipt_path.is_file():
            receipt = json.loads(receipt_path.read_text())
            status = receipt.get('status')
            # Neither a started receipt nor an inconsistent subprocess result is a pass.
            expected_code = {'passed': 0, 'failed': 1, 'blocked': 2}.get(status)
            if expected_code is None or expected_code != result.returncode:
                status = 'blocked'
            summary = dict(status=status, receipt=str(receipt_path), plan=str(compiled / 'plan.json'))
            failures = [row for row in receipt.get('steps', []) if row.get('result') == 'failed']
            if failures:
                summary['failed_step'] = failures[0]
            if receipt.get('reason'):
                summary['reason'] = receipt['reason']
            code = {'passed': 0, 'failed': 1, 'blocked': 2}[status]
        elif (not args.execute and result.returncode == 2
              and json.loads(result.stdout or '{}').get('status') == 'not_run'):
            summary = dict(status='not_run', validation='valid', plan=str(compiled / 'plan.json'),
                           next='Inspect the plan, then rerun with '+('--plan' if args.plan else '--compiled')+', a fresh --output directory, and --execute.')
            code = 0
        else:
            summary = dict(status='blocked', stage='runner', detail=result.stderr.strip(), plan=str(compiled / 'plan.json'))
            code = 2
        print(json.dumps(summary, indent=2))
        return code
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(json.dumps(dict(status='blocked', reason=str(error), output=str(output))), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
