#!/usr/bin/env python3
"""Report only the exact named control failures. Never return success."""
from pathlib import Path
import re
import subprocess
import sys

CASES = [('version', ('python3', '-I', 'release-infrastructure/tools/tool-release', 'validate', '--tag', 'v0.1.0'), ("FAIL release-version: v0.1.0 disagrees with src/wolf.pkg: ['0.1.1']",), False)]


def accepted(role, status, text, expected, live):
    if role == 'version':
        return status == 1 and text.splitlines() == list(expected)
    got = re.findall(r'^FAIL ([^ :\n]+)(?=[: \n]|$)', text, re.M)
    return status == 1 and sorted(got) == sorted(expected) and (not live or 'oracle=pinned' in text)


def main():
    valid = True
    evidence = Path('target/control-evidence')
    evidence.mkdir(parents=True, exist_ok=True)
    for role, argv, expect, oracle in CASES:
        completed = subprocess.run(argv, capture_output=True, text=True, errors='replace', timeout=480)
        output = completed.stdout + completed.stderr
        (evidence / (role + '.log')).write_text(output)
        print(f'RAW {role} exit={completed.returncode}', flush=True)
        for line in output.splitlines():
            print('  ' + line, flush=True)
        if not accepted(role, completed.returncode, output, expect, oracle):
            print('CONTROL MISMATCH ' + role, flush=True)
            valid = False
    if not valid:
        return 2
    for role, _argv, expect, _oracle in CASES:
        for row in expect:
            print(row if role == 'version' else 'FAIL ' + row, flush=True)
    return 1


if __name__ == '__main__':
    sys.exit(main())
