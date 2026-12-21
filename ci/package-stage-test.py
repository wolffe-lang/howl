from pathlib import Path
import importlib.util
import struct
import tempfile

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('package_stage', ROOT / 'packaging/stage-pax.py')
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)


def elf(machine=62, segment=1):
    header = bytearray(64)
    header[:6] = b'\x7fELF\x02\x01'
    struct.pack_into('<HH', header, 16, 2, machine)
    struct.pack_into('<Q', header, 32, 64)
    struct.pack_into('<HH', header, 54, 56, 1)
    return bytes(header) + struct.pack('<I', segment) + bytes(52)


with tempfile.TemporaryDirectory(prefix='package-stage-') as d:
    path = Path(d) / 'howl'
    for data, expected in [(elf(), True), (elf(segment=3), False),
                           (elf(machine=183), False), (elf()[:-1], False), (b'not ELF', False)]:
        path.write_bytes(data)
        assert stage.static_x86_64(path) is expected
print('PASS package-stage-static-elf')
