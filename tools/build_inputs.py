"""Make a private source snapshot carrying the inputs observed by the builder."""
import os
import re
import shutil
import subprocess
import tomllib

from tls_boundary import apply as apply_tls_boundary


def source_snapshot(root, out):
    toolchain = root / '.wolf-bin'
    wolf = toolchain / 'wolf'
    subprocess.run([str(root / 'tools/fetch-toolchain'), '--verify'], check=True)
    pin = tomllib.loads((root / 'wolf-toolchain.toml').read_text())
    env = dict(os.environ, WOLF_STD=str(toolchain / 'std'), SHELL='/bin/sh')
    # The default compiler runtime must come from the same verified archive.
    env['WOLF_RT_LIB'] = str(toolchain / 'libwolf_rt.a')
    compiler = subprocess.check_output([str(wolf), '--version'], env=env, text=True).splitlines()[0]
    if compiler != pin['wolf']['version_line']:
        raise SystemExit('compiler version line disagrees with the verified pin')
    manifest = (root / 'src/wolf.pkg').read_text()
    (version,) = re.findall(r'^\s*version:\s*"([0-9]+\.[0-9]+\.[0-9]+)"', manifest, re.M)
    src = out / 'src'
    if src.exists():
        shutil.rmtree(src)
    shutil.copytree(root / 'src', src)
    info = src / 'build_info/build_info.lu'
    compiler_line = f'Compiler: {compiler}'
    info.write_text('/// Package version read from the manifest.\n'
                    f'pub fn version() -> str {{\n    "{version}"\n}}\n\n'
                    '/// Compiler identity observed after verifying the staged toolchain.\n'
                    f'pub fn compiler() -> str {{\n    "{compiler_line}"\n}}\n')
    std = out / 'std'
    apply_tls_boundary(toolchain / 'std', std)
    env['WOLF_STD'] = str(std)
    return wolf, env
