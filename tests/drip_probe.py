#!/usr/bin/env python3
"""Observe the original timed drip and a deliberately delayed producer.

This is a test-only sensor, not a replacement comparison or a client clock
hook. Ordinary replay keeps its original row, capture and numeric band.
"""
import argparse,hashlib,importlib.util,json,os,pathlib,re,subprocess,tempfile,threading,time
ROOT=pathlib.Path(__file__).resolve().parents[1]

class Timeline:
 def __init__(self):self.lock=threading.Lock();self.events=[];self.child={}
 def event(self,kind,**fields):
  with self.lock:self.events.append(dict(kind=kind,at_ns=time.monotonic_ns(),**fields))

class ObservedSocket:
 def __init__(self,sock,timeline,stop,delay):self.sock=sock;self.timeline=timeline;self.stop=stop;self.delay=delay
 def __getattr__(self,key):return getattr(self.sock,key)
 def sendall(self,data):
  if data and data==b'x'*len(data) and self.delay:
   self.timeline.event('producer-wait',seconds=self.delay)
   if self.stop.wait(self.delay):
    self.timeline.event('send-cancelled',data_hex=data.hex());raise BrokenPipeError('probe stopped')
  start=time.monotonic_ns()
  try:self.sock.sendall(data)
  except OSError as e:
   self.timeline.event('send-error',start_ns=start,end_ns=time.monotonic_ns(),data_hex=data.hex(),error=type(e).__name__);raise
  self.timeline.event('send',start_ns=start,end_ns=time.monotonic_ns(),data_hex=data.hex())

class ChildRunner:
 def __init__(self,timeline,run=subprocess.run):self.timeline=timeline;self.actual_run=run
 def __getattr__(self,key):return getattr(subprocess,key)
 def run(self,*args,**kwargs):
  self.timeline.child={'start_ns':time.monotonic_ns()}
  try:p=self.actual_run(*args,**kwargs)
  except Exception as e:
   self.timeline.child.update(end_ns=time.monotonic_ns(),error=type(e).__name__);raise
  self.timeline.child.update(end_ns=time.monotonic_ns(),status=p.returncode,stdout_hex=(p.stdout or b'').hex(),stderr_hex=(p.stderr or b'').hex())
  return p

def observation_errors(raw):
 errors=[]
 if raw.get('status')!=28:errors.append('status-is-not-timeout')
 stdout=bytes.fromhex(raw.get('stdout_hex',''));stderr=bytes.fromhex(raw.get('stderr_hex',''))
 m=re.fullmatch(rb'curl: \(28\) Operation timed out after ([0-9]+) milliseconds with ([0-9]+) out of 100 bytes received\n',stderr)
 if m:
  if not 1000<=int(m[1])<=2000:errors.append('duration-outside-existing-band')
  if int(m[2])!=len(stdout):errors.append('counter-does-not-match-stdout')
 else:errors.append('unexpected-timeout-diagnostic')
 if stdout!=b'x'*len(stdout):errors.append('unexpected-body-bytes')
 return errors

def measure(binary,label,delay_ms):
 spec=importlib.util.spec_from_file_location('drip_fixture_'+label,ROOT/'tests/fixture.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
 timeline=Timeline();base=f.Server
 class ObservedServer(base):
  def serve(self,name,cid,sock):
   timeline.event('accept',listener=name,connection=cid)
   return super().serve(name,cid,ObservedSocket(sock,timeline,self.stop,delay_ms/1000))
 f.Server=ObservedServer;f.subprocess=ChildRunner(timeline)
 row=next(r for r in f.cases('timeout') if r['name']=='maxtime-drip')
 with tempfile.TemporaryDirectory(prefix='drip-probe-',dir=ROOT/'target') as d:
  try:result=f.execute(binary,row,pathlib.Path(d))
  except Exception as e:
   return dict(name=label,producer_delay_ms=delay_ms,option_args=row['args'],child=timeline.child,events=timeline.events,errors=['measurement-error:'+type(e).__name__+':'+str(e)])
 expected=json.loads((ROOT/'tests/captures/timeout.json').read_text())['cases']['maxtime-drip']
 raw=timeline.child;errors=observation_errors(raw)
 if result.get('duration_error'):errors.append(result['duration_error'])
 start=raw['start_ns'];sends=[dict(e,relative_start_ms=(e['start_ns']-start)/1000000,relative_end_ms=(e['end_ns']-start)/1000000) for e in timeline.events if e['kind']=='send']
 return dict(name=label,producer_delay_ms=delay_ms,option_args=row['args'],child=raw,client_wall_ms=(raw['end_ns']-start)/1000000,events=timeline.events,sends=sends,result=result,expected=expected,capture_agrees=result==expected,errors=errors)

def replay_evidence(root):
 # These are the ordinary gate's existing files. Do not rewrite their bytes
 # or substitute the fresh probe's result for the original failing sample.
 seen={};paths=sorted((root/'target').glob('diff-maxtime-drip.*.json'))
 if len(paths)==1:seen.update(diff=json.loads(paths[0].read_text()),diff_file=paths[0].name)
 elif paths:seen['diffs']={p.name:json.loads(p.read_text()) for p in paths}
 log=root/'target/timeout-durations.jsonl'
 if log.exists():
  for line in log.read_text().splitlines():
   row=json.loads(line)
   if row.get('name')=='maxtime-drip':seen['raw_stderr_hex']=row['stderr']
 return seen

def main():
 p=argparse.ArgumentParser();p.add_argument('--bin',type=pathlib.Path,default=ROOT/'target/native/howl');p.add_argument('--out',type=pathlib.Path,default=ROOT/'target/drip-probe.json');a=p.parse_args()
 a.out.parent.mkdir(parents=True,exist_ok=True)
 report=dict(revision=os.environ.get('HOWL_REV','unknown'),observations=[],purpose='diagnostic; ordinary replay is unchanged',ordinary_replay=replay_evidence(ROOT))
 for side,result in report['ordinary_replay'].get('diff',{}).items():
  print('REPLAY-DRIP '+side+' status='+str(result.get('status'))+' stdout_bytes='+str(len(bytes.fromhex(result.get('stdout',''))))+' stderr='+repr(bytes.fromhex(result.get('stderr','')))+' duration_error='+repr(result.get('duration_error')),flush=True)
 if 'raw_stderr_hex' in report['ordinary_replay']:print('REPLAY-DRIP-RAW '+repr(bytes.fromhex(report['ordinary_replay']['raw_stderr_hex'])),flush=True)
 a.out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 if not a.bin.is_file():
  report['setup_error']='no native binary; probe not run';a.out.write_text(json.dumps(report,indent=2)+'\n');print('FAIL drip-probe-no-native-binary');return 1
 binary=a.bin.resolve();report['binary_sha256']=hashlib.sha256(binary.read_bytes()).hexdigest()
 for label,delay_ms in [('original',0),('producer-delay-25ms',25)]:
  row=measure(binary,label,delay_ms);report['observations'].append(row)
  a.out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
  child=row['child'];stdout=bytes.fromhex(child.get('stdout_hex',''));stderr=bytes.fromhex(child.get('stderr_hex',''))
  print('DRIP-PROBE '+label+' status='+str(child.get('status'))+' stdout_bytes='+str(len(stdout))+' capture_agrees='+str(row.get('capture_agrees'))+' errors='+repr(row['errors']),flush=True)
  print('DRIP-STDERR '+label+' '+repr(stderr),flush=True)
  for event in row.get('sends',[]):print('DRIP-SEND '+label+' start_ms=%.3f end_ms=%.3f bytes=%d'%(event['relative_start_ms'],event['relative_end_ms'],len(bytes.fromhex(event['data_hex']))),flush=True)
 return 1 if any(r['errors'] for r in report['observations']) else 0

if __name__=='__main__':raise SystemExit(main())
