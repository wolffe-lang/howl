#!/usr/bin/env python3
"""Hosted macOS failures must preserve the data needed to diagnose them."""
import pathlib,re,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]

def macos_steps():
 text=(ROOT/'.github/workflows/ci.yml').read_text()
 block=text.split('\n  macos:\n',1)[1]
 return ['      - '+s for s in re.split(r'^      - ',block,flags=re.M)[1:]]

class MacOSEvidence(unittest.TestCase):
 def step(self,name):
  found=[s for s in macos_steps() if s.startswith('      - name: '+name+'\n')]
  self.assertEqual(len(found),1,'missing or duplicate macOS step: '+name)
  return found[0]
 def test_macos_failure_upload_always_runs(self):
  step=self.step('Keep macOS replay evidence')
  self.assertIn('\n        if: always()\n',step)
  self.assertIn('uses: actions/upload-artifact@v4',step)
  self.assertIn('name: macos-evidence',step)
 def test_macos_failure_upload_keeps_diffs_and_raw_timing(self):
  step=self.step('Keep macOS replay evidence')
  for name in ('target/diff-*.json','target/timeout-durations.jsonl','target/drip-probe.json'):
   self.assertIn(name,step)
 def test_probe_runs_after_replay_even_when_replay_fails(self):
  step=self.step('Measure the timed drip fixture')
  self.assertIn('\n        if: always()\n',step)
  self.assertIn('python3 -I tests/drip_probe_test.py',step)
  self.assertIn('python3 -I tests/drip_schedule_test.py',step)
  self.assertIn('python3 -I tests/drip_probe.py',step)
  text=''.join(macos_steps())
  self.assertLess(text.index('name: Replay the committed oracle captures natively'),text.index('name: Measure the timed drip fixture'))
  self.assertLess(text.index('name: Measure the timed drip fixture'),text.index('name: Keep macOS replay evidence'))

if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(MacOSEvidence))
 print(('PASS' if result.wasSuccessful() else 'FAIL')+' macos-evidence-contract')
 raise SystemExit(not result.wasSuccessful())
