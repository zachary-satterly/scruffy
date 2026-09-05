#!/usr/bin/env python3
"""Read-only installation diagnostics; discovery is not browser-operation proof."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ('SKILL.md', 'schema/audit-contract.json', 'schema/taxonomy.json',
            'scripts/render_dashboard.py', 'scripts/validate_audit.py',
            'scripts/verify_fixes.py', '.claude-plugin/plugin.json')


def git_read(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(['git', '-C', str(root), *args], capture_output=True,
                                text=True, timeout=5, check=False)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def diagnose(root: Path = ROOT, output_dir: Path | None = None) -> dict:
    checks = []
    def check(name, state, detail, remedy=''):
        checks.append(dict(name=name, status=state, detail=detail, remedy=remedy))
    missing = [name for name in REQUIRED if not (root / name).is_file()]
    check('Package files', 'blocked' if missing else 'available',
          ', '.join(missing) if missing else 'Required entrypoints found.',
          'Restore a complete Scruffy checkout.' if missing else '')
    version = None
    try:
        version = json.loads((root / '.claude-plugin/plugin.json').read_text())['version']
        for name in ('schema/audit-contract.json', 'schema/taxonomy.json'):
            if not isinstance(json.loads((root / name).read_text()), dict):
                raise ValueError('schema root must be an object')
        if not isinstance(version, str) or not version.strip():
            raise ValueError('missing version')
        check('Package metadata', 'available', f'Declared version: {version}.')
    except (OSError, ValueError, KeyError, TypeError):
        check('Package metadata', 'blocked', 'Metadata is missing or malformed.',
              'Restore package metadata, then run scripts/check.py.')
    supported = sys.version_info >= (3, 10)
    check('Python', 'available' if supported else 'blocked', sys.version.split()[0],
          '' if supported else 'Run with Python 3.10 or newer.')
    node = shutil.which('node')
    check('Dashboard regression runtime', 'available' if node else 'unavailable',
          'Node found on PATH.' if node else 'Node not found on PATH.',
          '' if node else 'Install Node to run dashboard JavaScript tests; static Python tooling remains usable.')
    # No credential/config inspection, host launch, network request, or browser launch.
    for host in ('codex', 'claude'):
        check(f'{host} command', 'available' if shutil.which(host) else 'unavailable',
              'Found on PATH.' if shutil.which(host) else 'Not found on PATH.',
              'CLI discovery does not prove installation in the host or available browser tools.')
    check('Live browser operation', 'not_run', 'A shell diagnostic cannot verify the host browser connection.',
          'In the host agent, open the target, operate one control, and record the observed state change.')
    check('Audit accuracy', 'not_run', 'No application was audited.',
          'Run a representative task with Scruffy and inspect its evidence.')
    if output_dir is not None:
        target = output_dir.expanduser().resolve()
        parent = target
        while not parent.exists() and parent != parent.parent:
            parent = parent.parent
        writable = parent.is_dir() and os.access(parent, os.W_OK) and (not target.exists() or target.is_dir())
        check('Output directory', 'available' if writable else 'blocked',
              'Existing directory or parent appears writable; no files were created.' if writable else 'Destination is not an accessible directory.',
              '' if writable else 'Choose an accessible directory for the audit bundle.')
    return dict(schema_version='1.0', package_version=version,
                checkout_commit=git_read(root, 'rev-parse', 'HEAD'),
                checkout_dirty=None if (status := git_read(root, 'status', '--porcelain')) is None else bool(status),
                status='blocked' if any(c['status']=='blocked' for c in checks) else 'installation_checked',
                checks=checks, limitations=['File presence is not package integrity or a passing test suite.',
                                           'No credentials, host configuration, or browser storage inspected.',
                                           'No host tools were invoked; browser access and audit quality remain unverified.'])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--output-dir', type=Path, help='Inspect destination accessibility without creating it.')
    args = parser.parse_args()
    result = diagnose(output_dir=args.output_dir)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print('Scruffy installation check')
        for row in result['checks']:
            print(f"[{row['status']}] {row['name']}: {row['detail']}")
            if row['remedy']:
                print('  ' + row['remedy'])
    return int(result['status']=='blocked')


if __name__ == '__main__':
    raise SystemExit(main())
