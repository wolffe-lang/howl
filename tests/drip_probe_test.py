#!/usr/bin/env python3
"""Controls for the test-only drip observer, without either HTTP client."""
import importlib.util,json,pathlib,subprocess,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]

class Socket:
 def __init__(self):self.sent=[]
 def sendall(self,data):self.sent.append(data)

class Stop:
 def __init__(self,cancel=False):self.calls=[];self.cancel=cancel
 def wait(self,seconds):self.calls.append(seconds);return self.cancel

class DripObserver(unittest.TestCase):
 def setUp(self):
  path=ROOT/'tests/drip_probe.py';self.assertTrue(path.is_file(),'probe module is absent')
  spec=importlib.util.spec_from_file_location('drip_probe',path);self.p=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.p)
 def test_exact_payload_and_send_times(self):
  timeline=self.p.Timeline();sock=Socket();stop=Stop();seen=self.p.ObservedSocket(sock,timeline,stop,0)
  seen.sendall(b'header');seen.sendall(b'x')
  self.assertEqual(sock.sent,[b'header',b'x']);self.assertEqual(stop.calls,[])
  sends=[e for e in timeline.events if e['kind']=='send']
  self.assertEqual([e['data_hex'] for e in sends],[b'header'.hex(),b'x'.hex()])
  self.assertTrue(all(e['start_ns']<=e['end_ns']<=e['at_ns'] for e in sends))
 def test_known_delay_applies_only_to_drip_bytes(self):
  timeline=self.p.Timeline();sock=Socket();stop=Stop();seen=self.p.ObservedSocket(sock,timeline,stop,.025)
  seen.sendall(b'header');seen.sendall(b'x')
  self.assertEqual(stop.calls,[.025]);self.assertEqual(sock.sent,[b'header',b'x'])
 def test_known_delay_also_applies_to_early_payload_pulses(self):
  timeline=self.p.Timeline();sock=Socket();stop=Stop();seen=self.p.ObservedSocket(sock,timeline,stop,.025)
  for data in (b'xxxx',b'xxx',b'xxx'):seen.sendall(data)
  self.assertEqual(stop.calls,[.025,.025,.025]);self.assertEqual(sock.sent,[b'xxxx',b'xxx',b'xxx'])
 def test_cancelled_delay_does_not_claim_a_send(self):
  timeline=self.p.Timeline();sock=Socket();seen=self.p.ObservedSocket(sock,timeline,Stop(True),.025)
  with self.assertRaises(BrokenPipeError):seen.sendall(b'x')
  self.assertEqual(sock.sent,[])
  self.assertEqual([e['kind'] for e in timeline.events],['producer-wait','send-cancelled'])
 def test_child_result_preserves_raw_bytes(self):
  timeline=self.p.Timeline();stderr=b'curl: (28) Operation timed out after 1001 milliseconds with 8 out of 100 bytes received\n'
  child=subprocess.CompletedProcess(['fixture'],28,b'x'*8,stderr)
  runner=self.p.ChildRunner(timeline,run=lambda *a,**kw:child)
  self.assertIs(runner.run(['fixture']),child)
  self.assertEqual(timeline.child['stdout_hex'],(b'x'*8).hex());self.assertEqual(timeline.child['stderr_hex'],stderr.hex())
  self.assertLessEqual(timeline.child['start_ns'],timeline.child['end_ns'])
 def test_probe_is_not_a_ten_byte_normalizer(self):
  raw=dict(status=28,stdout_hex=(b'x'*8).hex(),stderr_hex=b'curl: (28) Operation timed out after 1000 milliseconds with 8 out of 100 bytes received\n'.hex())
  self.assertEqual(self.p.observation_errors(raw),[])
  wrong=dict(raw,stderr_hex=bytes.fromhex(raw['stderr_hex']).replace(b'with 8',b'with 7').hex())
  self.assertIn('counter-does-not-match-stdout',self.p.observation_errors(wrong))
 def test_existing_duration_band_is_not_widened(self):
  for n in (999,2001):
   raw=dict(status=28,stdout_hex=(b'x'*10).hex(),stderr_hex=('curl: (28) Operation timed out after %s milliseconds with 10 out of 100 bytes received\n'%n).encode().hex())
   self.assertIn('duration-outside-existing-band',self.p.observation_errors(raw))
 def test_replay_diff_and_raw_stderr_are_preserved(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);target=root/'target';target.mkdir()
   diff={'expected':{'status':28,'stdout':(b'x'*10).hex()},'actual':{'status':28,'stdout':(b'x'*8).hex()}}
   (target/'diff-maxtime-drip.example.json').write_text(json.dumps(diff))
   raw=b'curl: (28) Operation timed out after 1012 milliseconds with 8 out of 100 bytes received\n'
   (target/'timeout-durations.jsonl').write_text(json.dumps({'name':'maxtime-drip','stderr':raw.hex()})+'\n')
   seen=self.p.replay_evidence(root)
   self.assertEqual(seen['diff'],diff);self.assertEqual(seen['raw_stderr_hex'],raw.hex())

if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DripObserver))
 print(('PASS' if result.wasSuccessful() else 'FAIL')+' drip-observer-controls')
 raise SystemExit(not result.wasSuccessful())
