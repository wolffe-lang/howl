#!/usr/bin/env python3
"""Keep exact drip bytes away from the deadline under observed timer jitter."""
import importlib.util,pathlib,unittest
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('timeout_cases',ROOT/'tests/cases/timeout.py');cases=importlib.util.module_from_spec(spec);spec.loader.exec_module(cases)

def sends(row,sleep_extra=0,producer_extra=0):
 """Project the row's payload-send times, with explicit worst observed waits."""
 at=Fraction(0);out=[];sleep_extra=Fraction(str(sleep_extra));producer_extra=Fraction(str(producer_extra))
 for step in row['script']:
  ops=([('send',step['send'])] if 'send' in step else [])+step.get('ops',[])
  for op in ops:
   if op[0]=='send':
    data=op[1]
    if data and data==b'x'*len(data):at+=producer_extra;out.append((at,data))
   elif op[0]=='sleep':at+=Fraction(str(op[1]))+sleep_extra
   elif op[0]=='drip':
    for _ in range(op[3]):
     at+=producer_extra;out.append((at,op[1]));at+=Fraction(str(op[2]))+sleep_extra
   elif op[0]=='hold':return out
 return out

class DripSchedule(unittest.TestCase):
 def setUp(self):self.row=next(r for r in cases.cases() if r['name']=='maxtime-drip')
 def test_nominal_payload_has_a_guard_gap(self):
  self.assertEqual(self.row['args'],['-m','1']);self.assertEqual(self.row['limits'],[1000])
  trace=sends(self.row);early=[(at,data) for at,data in trace if at<1]
  self.assertEqual(b''.join(data for _,data in early),b'x'*10)
  self.assertLessEqual(max(at for at,_ in early),.201)
  self.assertGreaterEqual(min(at for at,_ in trace if at>=1),1.5)
 def test_observed_wait_overshoots_keep_the_same_ten_bytes(self):
  # Normal: up to 180ms for a 100ms wait. Controlled producer: an extra
  # 101ms per payload wait. Combining both maxima is conservative.
  for sleep_extra,producer_extra in [(.08,0),(.08,.101)]:
   with self.subTest(sleep_extra=sleep_extra,producer_extra=producer_extra):
    early=[(at,data) for at,data in sends(self.row,sleep_extra,producer_extra) if at<1]
    self.assertEqual(b''.join(data for _,data in early),b'x'*10)
    self.assertLessEqual(max(at for at,_ in early),.664)

if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DripSchedule))
 print(('PASS' if result.wasSuccessful() else 'FAIL')+' drip-guard-schedule')
 raise SystemExit(not result.wasSuccessful())
