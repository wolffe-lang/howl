#!/usr/bin/env python3
"""Run the inherited HTTPS leaf at two controls and six exact plant revisions."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# Staging writes target/ as root; the runner owns this separate directory.
LOG = ROOT / 'https-plant-logs'
CASES = (
    ('hw06-redirect', 'ead7fd0d19f4d3927d7a1fb763b935dd82f120b9', 28, None),
    ('hw06-plant-ip-target-ead7fd0d', 'ac458b849f5cba68e5e8890ce41f67a06cfb2fbb', 28, 'https-redir-ip-host'),
    ('hw06-plant-trust-target-ead7fd0d', '922b67293ac7cd85825cc1d9568f51a6bec13cb6', 28, 'https-redir-no-cacert'),
    ('hw06-plant-url-scheme-ead7fd0d', 'ae4303b05cf2ccc7e9744fe0a90047f3cf0b156f', 28, 'https-scheme-writeout'),
    ('hw06-trust', 'a9511da55575b0447590089ab06eeb8fcf86c9fa', 37, None),
    ('hw06-plant-cert-dir-a9511da5', 'c3c1a5466cbc0a9f92963a4751abe7960db2c29c', 37, 'https-ssl-cert-dir-refused'),
    ('hw06-plant-cli-first-a9511da5', '895236e178c396c64794aed3b91db98989aecd16', 37, 'https-env-cli-wins'),
    ('hw06-plant-trust-order-a9511da5', '5fbb1dc15b961a018cf55e2fa1694509a3d5130b', 37, 'https-env-precedence'),
)


def exact(code, log, count, row):
    rows = re.findall(r'^FAIL (https-[a-z0-9-]+)(?: |$)', log, re.M)
    summary = re.findall(r'^SUMMARY https .*$', log, re.M)
    passes = re.findall(r'^PASS (https-[a-z0-9-]+)$', log, re.M)
    names = passes + rows
    red = int(row is not None)
    want = f'SUMMARY https pass={count-red} fail={red} of {count} oracle=pinned'
    return (code == red and summary == [want] and len(names) == len(set(names)) == count
            and rows == ([row] if row else []) and log.splitlines().count('PASS build-native') == 1)


def self_test():
    sample = ('PASS build-native\nPASS https-witness-a\nFAIL https-witness-b howl mismatch\n'
              'SUMMARY https pass=1 fail=1 of 2 oracle=pinned\n')
    assert exact(1, sample, 2, 'https-witness-b')
    assert not exact(0, sample, 2, 'https-witness-b')
    assert not exact(1, sample, 2, 'https-witness-c')
    assert not exact(1, sample.replace('oracle=pinned', 'oracle=not-on-this-host'), 2, 'https-witness-b')
    assert not exact(1, sample.replace('https-witness-a', 'https-witness-b'), 2, 'https-witness-b')
    assert not exact(1, sample.replace('PASS build-native\n', ''), 2, 'https-witness-b')
    assert len(CASES) == len({case[1] for case in CASES}) == 8
    print('PASS https-plant-exact-parser', flush=True)


def take(ref, sha, out):
    subprocess.run(['git', 'fetch', '--no-tags', 'origin', f'refs/heads/{ref}'], cwd=ROOT, check=True)
    fetched = subprocess.check_output(['git', 'rev-parse', 'FETCH_HEAD'], cwd=ROOT, text=True).strip()
    if fetched != sha:
        raise ValueError(f'wrong ref: {ref} expected {sha}, got {fetched}')
    with tempfile.TemporaryDirectory(prefix='build-', dir=LOG) as temp:
        where = Path(temp)
        archive = where / 'src.tar'
        with archive.open('wb') as sink:
            subprocess.run(['git', 'archive', sha], cwd=ROOT, stdout=sink, check=True)
        with archive.open('rb') as source:
            subprocess.run(['tar', '-xf', '-', '-C', where], stdin=source, check=True)
        archive.unlink()
        prefix = 'export HOME=/work/target/home TMPDIR=/work/target/tmp SHELL=/bin/sh; '
        script = prefix + 'mkdir -p "$HOME" "$TMPDIR"; tools/fetch-oracle --verify; tools/build; tools/https-test'
        with out.open('wb') as sink:
            did = subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--cpus', '2', '--memory', '6g',
                                  '--memory-swap', '6g', '--pids-limit', '256',
                                  '--user', f'{os.getuid()}:{os.getgid()}',
                                  '-v', f'{where}:/work', '-v', f'{ROOT / ".wolf-bin"}:/work/.wolf-bin:ro',
                                  'howl-ready', 'timeout', '240', 'sh', '-ec', script], stdout=sink,
                                 stderr=subprocess.STDOUT, timeout=270)
    return did.returncode


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    self_test()
    if args.self_test:
        return 0
    if not shutil.which('docker') or not (ROOT / '.wolf-bin' / 'identity.json').is_file():
        p.error('host workflow did not stage Docker and the pinned compiler')
    LOG.mkdir(parents=True, exist_ok=True)
    good = 0
    for ref, sha, total, row in CASES:
        out = LOG / f'{ref}.log'
        try:
            code = take(ref, sha, out)
            data = out.read_bytes()
            sha256 = hashlib.sha256(data).hexdigest()
            log = data.decode(errors='replace')
            ok = exact(code, log, total, row)
            got = ','.join(re.findall(r'^FAIL (https-[a-z0-9-]+)(?: |$)', log, re.M)) or '-'
            detail = f'exit={code} found={got} sha256={sha256}'
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            ok = False
            detail = f'not-run={type(exc).__name__}'
            with out.open('a') as sink:
                sink.write(f'NOT-RUN {exc}\n')
        good += int(ok)
        print(f'HTTPS-EXACT ref={ref} head={sha} want={row or "-"} {detail} exact={"yes" if ok else "no"}',
              flush=True)
    print(f'SUMMARY HTTPS-EXACT exact={good} of={len(CASES)}', flush=True)
    return int(good != len(CASES))


if __name__ == '__main__':
    raise SystemExit(main())
