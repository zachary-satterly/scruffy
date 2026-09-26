#!/usr/bin/env python3
"""Point Scruffy at one page and get a first assessment.

Opens the page in a fresh headless context, enumerates its controls, and runs the
generic adverse transitions that need no hand-written plan: edit then reload,
save claim then reload, rejected save then retry, cancel then wait, completion
claim then wait, and a fast follow-up search query behind a slower one. Each
observation reports what the interface said, what was observed, and a disposition:
candidate (a claim contradicted by behavior), consistent (a claim upheld under this
probe), or observed (no claim to judge). Every candidate gets a runner plan under
plans/ that asserts the healthy expectation, so it fails now and passes after a fix.

Dry-run is the default; --execute operates the target. Nothing is installed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DISPOSITION_ORDER = {'candidate': 0, 'consistent': 1, 'observed': 2}


def render(report: dict) -> str:
    lines = [f"Scruffy probe: {report['target'].get('url') or 'local file'} — {report['status']}"]
    rows = sorted(report.get('observations', []), key=lambda o: (DISPOSITION_ORDER.get(o['disposition'], 9), o.get('sample') or ''))
    for o in rows:
        claim = o.get('claim') or 'no claim'
        lines.append(f"  {o['disposition']:<10} {o['probe']:<28} {o.get('sample') or ''} {o['control']}")
        lines.append(f"             said: {claim}")
        lines.append(f"             observed: {o['observed']}")
        if o.get('reusable_check'):
            lines.append(f"             check: {o['reusable_check']}")
    for s in report.get('not_run', []):
        lines.append(f"  not run    {s['control']}: {s['reason']}")
    summary = report.get('summary')
    if summary:
        lines.append(f"  {summary['candidates']} candidate(s), {summary['consistent']} consistent, {summary['observed']} observed, {summary['not_run']} not run; {summary['plans']} reusable plan(s)")
    lines.append('  A candidate is a claim the page made and then contradicted under this probe. It is a lead to verify, not a verdict.')
    if report.get('reason'):
        lines.append(f"  reason: {report['reason']}")
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--target-file', type=Path, help='Self-contained HTML page.')
    target.add_argument('--url', help='Running page; a fresh unauthenticated context is used.')
    parser.add_argument('--revision', help='Declared source revision; required with --url.')
    parser.add_argument('--output', type=Path, required=True, help='Fresh directory for probe.json, before.png and plans/.')
    parser.add_argument('--tool-root', type=Path, required=True, help='Existing trusted project or node_modules directory with Playwright.')
    parser.add_argument('--channel', help='Existing browser channel, e.g. chrome; otherwise bundled Chromium.')
    parser.add_argument('--execute', action='store_true', help='Operate the target; omission only validates arguments.')
    parser.add_argument('--json', action='store_true', help='Print the runner summary as JSON instead of the table.')
    args = parser.parse_args(argv)
    if args.url and not args.revision:
        parser.error('--url requires --revision')
    node = shutil.which('node')
    output = args.output.expanduser().resolve()
    if not node or output.exists():
        print(json.dumps(dict(status='blocked', reason='Node is unavailable.' if not node else 'Output directory already exists.')), file=sys.stderr)
        return 2
    command = [node, str(ROOT / 'scripts/probe.mjs'), '--tool-root', str(args.tool_root.expanduser().resolve()), '--output', str(output)]
    command += ['--target-file', str(args.target_file.expanduser().resolve())] if args.target_file else ['--url', args.url, '--revision', args.revision]
    if args.channel:
        command += ['--channel', args.channel]
    if args.execute:
        command.append('--execute')
    result = subprocess.run(command, capture_output=True, text=True, timeout=240)
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr)
    if args.json or not args.execute or not (output / 'probe.json').exists():
        print(result.stdout.strip() or json.dumps(dict(status='blocked', reason='No runner output.')))
        return result.returncode
    print(render(json.loads((output / 'probe.json').read_text(encoding='utf-8'))))
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
