#!/usr/bin/env python3
"""The explicit typed clock field is the only comparison exception."""
import importlib.util,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[2]
helper=root/'tests/tls/duration_field.py'
if not helper.is_file():
 print('FAIL tls-render-duration-field-only kind=missing-comparator-no-execution',flush=True)
 raise SystemExit(1)
spec=importlib.util.spec_from_file_location('tls_duration_field',helper)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
prefix=b'curl: (28) Operation timed out after '
suffix=b' milliseconds with 1 bytes received\n'
field=m.DurationField(prefix,suffix)
want=prefix+b'300'+suffix;different=prefix+b'301'+suffix
cases=[m.equal(want,want),not m.equal(different,want),m.equal(different,want,field)]
for bad in [
 b'howl: (28) Operation timed out after 301'+suffix,
 b'curl: (35) Operation timed out after 301'+suffix,
 b'curl: (28) TLS receive failed after 301'+suffix,
 prefix+b'301 milliseconds with 2 bytes received\n',
 prefix+b'301'+suffix.rstrip(b'\n'),
 prefix+b'3x1'+suffix,prefix+b'0301'+suffix,prefix+b'+301'+suffix,
 prefix+b'301.0'+suffix,prefix+b'\n301'+suffix,prefix+b'9223372036854775808'+suffix,
 prefix+b'301'+suffix+b'extra\n']:
 cases.append(not m.equal(bad,want,field))
cases += [not m.equal(b'301',b'300',m.DurationField(b'',b'')),
          not m.equal(prefix+b''+suffix,want,field),
          m.equal(prefix+b'0'+suffix,want,field)]
ok=all(cases)
print(('PASS ' if ok else 'FAIL ')+'tls-render-duration-field-only',flush=True)
raise SystemExit(0 if ok else 1)
