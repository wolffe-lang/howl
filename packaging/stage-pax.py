#!/usr/bin/env python3
"""Stage unsigned paxage files from an already qualified PAX build; do not publish."""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import struct
import subprocess


def digest(path):
    with path.open('rb') as blob:
        return hashlib.file_digest(blob, 'sha256').hexdigest()


def static_x86_64(path):
    with path.open('rb') as f:
        header = f.read(64)
        if len(header) != 64 or header[:6] != b'\x7fELF\x02\x01':
            return False
        kind, machine = struct.unpack_from('<HH', header, 16)
        off = struct.unpack_from('<Q', header, 32)[0]
        stride, count = struct.unpack_from('<HH', header, 54)
        if kind not in (2, 3) or machine != 62 or stride != 56 or not 0 < count < 128:
            return False
        f.seek(off)
        for _ in range(count):
            entry = f.read(stride)
            if len(entry) != stride or struct.unpack_from('<I', entry)[0] == 3:
                return False
        return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('pxg', 'binary', 'source', 'buildinfo', 'out'):
        p.add_argument('--' + name, required=True, type=pathlib.Path)
    p.add_argument('--binary-sha256', required=True)
    p.add_argument('--epoch', type=int, required=True)
    args = p.parse_args()
    root = pathlib.Path(__file__).resolve().parent.parent
    (version,) = re.findall(r'^\s*version:\s*"([0-9]+\.[0-9]+\.[0-9]+)"', (root / 'src/wolf.pkg').read_text(), re.M)
    if args.epoch < 0 or digest(args.binary) != args.binary_sha256 or not static_x86_64(args.binary):
        p.error('expected the exact digest of a qualified static x86-64 ELF')
    out = args.out.resolve()
    out.mkdir(mode=0o700)
    pkgver = version + '-1'
    name = 'howl-' + pkgver
    tree = out / 'tree'
    bin_dir = tree / 'usr/bin'
    bin_dir.mkdir(parents=True)
    shutil.copyfile(args.binary, bin_dir / 'howl')
    (bin_dir / 'howl').chmod(0o755)
    share = tree / 'usr/share/doc/howl'
    share.mkdir(parents=True)
    for filename in ('LICENSE', 'LICENSE-TRAINING-DATA', 'README.md', 'CHANGELOG.md'):
        shutil.copyfile(root / filename, share / filename)
        (share / filename).chmod(0o644)
    for directory in (tree, *[entry for entry in tree.rglob('*') if entry.is_dir()]):
        directory.chmod(0o755)
    build = out / (name + '.buildinfo')
    shutil.copyfile(args.buildinfo, build)
    source_digest = digest(args.source)
    template = out / 'template.manifest'
    template.write_text('manifest { schema: 1, features: [], name: "howl", '
                        f'version: "{pkgver}", arch: "x86_64", slot: "default", license: "GPL-3.0-or-later", '
                        'sources: [source { name: "howl-source", '
                        f'sha256: "{source_digest}", length: {args.source.stat().st_size} }}], '
                        f'buildinfo: "{digest(build)}", installed_bytes: 0, installed_inodes: 0, '
                        'requires: [], optional: [], conflicts: [], replaces: [], provides: [], '
                        'files: [], configs: [], actions: [] }\n')
    pxg = str(args.pxg.resolve())
    subprocess.run([pxg, 'pack', tree, template, out, '--epoch', str(args.epoch)], check=True)
    payload, manifest = (out / (name + suffix) for suffix in ('.payload.tar', '.manifest'))
    subprocess.run([pxg, 'verify-payload', payload, '--length', str(payload.stat().st_size),
                    '--manifest', manifest], check=True)
    sidecar = dict(schema=1, name='howl', version=pkgver, architecture='x86_64', slot='default',
                   manifest_sha256=digest(manifest), summary='Experimental HTTP/1.1 client with verified TLS 1.3',
                   upstream_url='https://github.com/wolffe-lang/howl')
    (out / (name + '.site-data')).write_text(json.dumps(sidecar, sort_keys=True) + '\n')
    print('PASS staged unsigned howl package and manifest-bound site data; no publication')


if __name__ == '__main__':
    main()
