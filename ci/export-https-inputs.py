#!/usr/bin/env python3
"""Export the staged toolchain and the complete pinned curl link closure."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib

ROOT = Path('/work')
CURL = Path('/opt/howl-oracle/bin/curl')
LOADER = Path('/lib64/ld-linux-x86-64.so.2')
PACK = ROOT / 'target' / 'https-offline-inputs.tar.gz'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def linked(loader, binary, lib=None):
    cmd = [str(loader), '--inhibit-cache']
    if lib is not None:
        cmd += ['--library-path', str(lib)]
    cmd += ['--list', str(binary)]
    out = subprocess.check_output(cmd, text=True, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
    return links_of(out, loader)


def links_of(out, loader):
    result = {}
    for line in out.splitlines():
        line = line.strip()
        mapped = re.fullmatch(r'(\S+) => (/\S+) \(0x[0-9a-f]+\)', line)
        if mapped:
            soname, actual = mapped.groups()
            if Path(soname).name == LOADER.name:
                if Path(actual).resolve() != loader.resolve():
                    raise ValueError('loader entry does not name the invoked loader: ' + line)
                continue
            if '/' in soname:
                raise ValueError('absolute dependency name is not the loader: ' + line)
        else:
            entry = re.fullmatch(r'(/\S+) \(0x[0-9a-f]+\)', line)
            if entry:
                actual, = entry.groups()
                # The loader itself may appear as a bare path.
                if 'ld-linux' in Path(actual).name or Path(actual).resolve() == loader.resolve():
                    continue
                soname = Path(actual).name
            elif re.fullmatch(r'linux-vdso\.so\.1 \(0x[0-9a-f]+\)', line):
                continue
            else:
                raise ValueError('unrecognized or unresolved loader entry: ' + line)
        if soname in result:
            raise ValueError(f'duplicate ELF dependency: {soname}')
        result[soname] = Path(actual)
    return result


def self_test():
    loader = Path('/work/target/offline-test/curl/ld-linux-x86-64.so.2')
    sample = ("linux-vdso.so.1 (0x01)\n"
              "libc.so.6 => /work/target/offline-test/curl/lib/libc.so.6 (0x02)\n"
              f"/lib64/ld-linux-x86-64.so.2 => {loader} (0x03)\n")
    assert links_of(sample, loader) == {'libc.so.6': Path('/work/target/offline-test/curl/lib/libc.so.6')}
    try:
        links_of(sample.replace('/lib64/ld-linux-x86-64.so.2', '/not-the-loader.so'), loader)
    except ValueError:
        pass
    else:
        raise ValueError('parser accepted a different absolute mapping')
    print('PASS loader mapping parser', flush=True)


def main():
    self_test()
    if sys.argv[1:] == ['--self-test']:
        return
    if sys.argv[1:]:
        raise SystemExit('usage: export-https-inputs.py [--self-test]')
    pin = tomllib.loads((ROOT / 'howl-oracle.toml').read_text())['oracle']
    for argv in (['tools/fetch-oracle', '--verify'], ['tools/fetch-toolchain', '--verify']):
        subprocess.run(argv, cwd=ROOT, check=True)
    PACK.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='offline-', dir=PACK.parent) as tmp:
        dst = Path(tmp) / 'inputs'
        package = dst / 'curl'
        lib = package / 'lib'
        lib.mkdir(parents=True)
        binary, loader = package / 'curl', package / 'ld-linux-x86-64.so.2'
        shutil.copy2(CURL, binary)
        shutil.copy2(LOADER, loader)
        got = linked(LOADER, CURL)
        # The loader can list its own SONAME as a mapping instead of a bare path.
        got = {n: p for n, p in got.items() if p.resolve() != LOADER.resolve()}
        want = {'libssl.so.3': 'libssl_sha256', 'libcrypto.so.3': 'libcrypto_sha256',
                'libnghttp2.so.14': 'libnghttp2_sha256', 'libz.so.1': 'libz_sha256'}
        for soname, key in want.items():
            if soname not in got or sha(got[soname]) != pin[key]:
                raise ValueError(f'pinned library identity differs: {soname}')
        if 'libc.so.6' not in got or sha(binary) != pin['binary_sha256']:
            raise ValueError('libc missing or curl executable does not match its pin')
        for soname, actual in sorted(got.items()):
            shutil.copy2(actual, lib / soname)
        packed = linked(loader, binary, lib)
        packed = {n: p for n, p in packed.items() if 'ld-linux' not in n}
        if set(packed) != set(got) or any(p.resolve().parent != lib for p in packed.values()):
            raise ValueError(f'loader resolved outside the exported closure: {packed!r}')
        version = subprocess.check_output([str(loader), '--inhibit-cache', '--library-path', str(lib),
                                           str(binary), '-q', '--version'], cwd=dst, text=True,
                                          env={'HOME': str(dst), 'SHELL': '/bin/sh', 'LC_ALL': 'C'})
        if not version.startswith(f'curl {pin["version"]} '):
            raise ValueError('wrong pinned curl version from copied loader')
        (dst / 'curl-version.txt').write_text(version)
        shutil.copy2(ROOT / 'howl-oracle.toml', dst / 'howl-oracle.toml')
        shutil.copy2(ROOT / 'wolf-toolchain.toml', dst / 'wolf-toolchain.toml')
        wolf = ROOT / '.wolf-bin'
        if any(p.is_symlink() for p in wolf.rglob('*')):
            raise ValueError('staged toolchain contains a symlink')
        shutil.copytree(wolf, dst / '.wolf-bin')
        files = sorted(p for p in dst.rglob('*') if p.is_file())
        (dst / 'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(dst)}\n' for p in files))
        with tarfile.open(PACK, mode='w:gz', compresslevel=4) as archive:
            archive.add(dst, arcname='inputs')
    total = sha(PACK)
    PACK.with_suffix('.gz.sha256').write_text(f'{total}  {PACK.name}\n')
    print(f'OFFLINE-INPUTS curl={pin["version"]} libraries={len(got)} files={len(files)} sha256={total}', flush=True)


if __name__ == '__main__':
    main()
