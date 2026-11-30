#!/usr/bin/env python3
"""Loopback-only scripted HTTP/1 fixture and immutable byte captures."""
import hashlib,json,os,pathlib,socket,subprocess,tempfile,threading
ROOT=pathlib.Path(__file__).resolve().parent.parent
PORT=18780

def cases():
 rows=[]
 for n in range(52):
  body=bytes((i*31+n)%256 for i in range(n*7))
  rows.append(dict(name=f'length-{n:02d}',body=body,mode='length',args=['-o','body'] if n%3==0 else []))
 for n in range(60):
  body=bytes((i*17+n)%256 for i in range(n*5))
  rows.append(dict(name=f'chunks-{n:02d}',body=body,mode='chunked',chunk=n%11+1,args=['-i'] if n%4==0 else [],trailers=n%3==0))
 for n in range(36):rows.append(dict(name=f'close-{n:02d}',body=(f'close {n}\n').encode()*n,mode='close',args=['-o','body'] if n%2 else []))
 for n in range(32):rows.append(dict(name=f'head-{n:02d}',body=b'not sent',mode='length',args=['-I']+(['-o','head'] if n%2 else []),status=200+n%4))
 for n in range(24):rows.append(dict(name=f'fail-{n:02d}',body=f'error {n}'.encode(),mode='length',status=400+n,args=['-f']+(['-i'] if n%2 else [])))
 for n in range(24):rows.append(dict(name=f'headers-{n:02d}',body=b'OK',mode='length',args=['-H',f'X-First: {n}','-H','Accept: custom','-H','X-Last: z','-A',f'fixture/{n}']))
 for n in range(20):rows.append(dict(name=f'remote-name-{n:02d}',body=b'file',mode='length',path=['/file.txt?q=2','/dir/','/a%20b%2Fc','/'][n%4],args=['-O']))
 for n in range(20):rows.append(dict(name=f'writeout-{n:02d}',body=b'body',mode='length',args=['-o','body','-w',['%{http_code}\n','%{size_download} %{size_upload}\n','%{method} %{http_version}\n','%{filename_effective}\n','%{num_headers} %{num_connects}\n'][n%5]]))
 rows += [dict(name='fail-output-preserve',mode='length',status=404,body=b'error',args=['-f','-o','body'],inputs={'body':b'previous'}),dict(name='empty-output-preserve',mode='empty',body=b'',args=['-o','body'],inputs={'body':b'previous'}),dict(name='fail-output-absent',mode='length',status=404,body=b'error',args=['-f','-o','body']),dict(name='empty-output-absent',mode='empty',body=b'',args=['-o','body']),dict(name='zero-output-truncate',mode='length',body=b'',args=['-o','body'],inputs={'body':b'previous'})]
 rows += [dict(name='empty-reply',mode='empty',body=b'',args=[]),dict(name='truncated',mode='truncated',body=b'abc',args=[]),dict(name='informational',mode='info',body=b'OK',args=['-i'])]
 for name,raw in FRAMING.items():
  rows.append(dict(name='framing-'+name,mode='raw',raw=raw,body=b'',args=[]))
  if name!='header-folded':rows.append(dict(name='framing-'+name+'-i',mode='raw',raw=raw,body=b'',args=['-i','-w','%{response_code} %{size_download} %{num_headers}']))
 return rows

# Literal responses, never repaired by the fixture. Folded headers have only a
# body/exit row: their unfolded -i presentation is listed in tests/not-yet.txt.
_OK=b'HTTP/1.1 200 OK\r\n';_TE=_OK+b'Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n'
FRAMING={
 'length-letters':_OK+b'Content-Length: abc\r\nConnection: close\r\n\r\nOK',
 'length-negative':_OK+b'Content-Length: -1\r\nConnection: close\r\n\r\nOK',
 'length-plus':_OK+b'Content-Length: +2\r\nConnection: close\r\n\r\nOK',
 'length-empty':_OK+b'Content-Length: \r\nConnection: close\r\n\r\nOK',
 'length-trailing-space':_OK+b'Content-Length: 2 \r\nConnection: close\r\n\r\nOK',
 'length-list':_OK+b'Content-Length: 2, 2\r\nConnection: close\r\n\r\nOK',
 'length-leading-zero':_OK+b'Content-Length: 02\r\nConnection: close\r\n\r\nOK',
 'length-tab':_OK+b'Content-Length:\t2\t\r\nConnection: close\r\n\r\nOK',
 'length-huge':_OK+b'Content-Length: 99999999999999999999\r\nConnection: close\r\n\r\nOK',
 'length-max':_OK+b'Content-Length: 9223372036854775807\r\nConnection: close\r\n\r\nOK',
 'length-duplicate-same':_OK+b'Content-Length: 2\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'length-duplicate-differ':_OK+b'Content-Length: 2\r\nContent-Length: 3\r\nConnection: close\r\n\r\nOK',
 'length-second-bad':_OK+b'X-A: 1\r\nContent-Length: x\r\nConnection: close\r\n\r\nOK',
 'header-no-colon':_OK+b'Garbage\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'header-latin1':_OK+b'X-Name: Caf\xe9\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'header-folded':_OK+b'X-A: 1\r\n continued\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'te-and-length':_OK+b'Transfer-Encoding: chunked\r\nContent-Length: 50\r\nConnection: close\r\n\r\n2\r\nOK\r\n0\r\n\r\n',
 'te-uppercase':_OK+b'TRANSFER-ENCODING: CHUNKED\r\nConnection: close\r\n\r\n2\r\nOK\r\n0\r\n\r\n',
 'chunk-no-digits':_TE+b';ext\r\nOK\r\n0\r\n\r\n',
 'chunk-empty-line':_TE+b'\r\nOK\r\n0\r\n\r\n',
 'chunk-letters':_TE+b'zz\r\nOK\r\n0\r\n\r\n',
 'chunk-leading-space':_TE+b' 2\r\nOK\r\n0\r\n\r\n',
 'chunk-upper-hex':_TE+b'A\r\n0123456789\r\n0\r\n\r\n',
 'chunk-space-before-ext':_TE+b'2 ;x\r\nOK\r\n0\r\n\r\n',
 'chunk-trailing-space':_TE+b'2 \r\nOK\r\n0\r\n\r\n',
 'chunk-tab-ext':_TE+b'2\t;x\r\nOK\r\n0\r\n\r\n',
 'chunk-space-garbage':_TE+b'2 x\r\nOK\r\n0\r\n\r\n',
 'chunk-hex16-two':_TE+b'0000000000000002\r\nOK\r\n0\r\n\r\n',
 'chunk-hex17-two':_TE+b'00000000000000002\r\nOK\r\n0\r\n\r\n',
 'chunk-hex18-two':_TE+b'000000000000000002\r\nOK\r\n0\r\n\r\n',
 'chunk-hex18-f':_TE+b'FFFFFFFFFFFFFFFFFF\r\nOK\r\n0\r\n\r\n',
 'chunk-hex16-f':_TE+b'FFFFFFFFFFFFFFFF\r\nOK\r\n0\r\n\r\n',
 'chunk-hex17-big':_TE+b'10000000000000000\r\nOK\r\n0\r\n\r\n',
 'chunk-hex16-max':_TE+b'7FFFFFFFFFFFFFFF\r\nOK\r\n0\r\n\r\n',
 'chunk-missing-crlf':_TE+b'2\r\nOKXX0\r\n\r\n',
 'chunk-data-cr-only':_TE+b'2\r\nOK\rX0\r\n\r\n',
 'chunk-data-lf':_TE+b'2\r\nOK\n0\r\n\r\n',
 'chunk-all-lf':_TE+b'2\nOK\n0\n\n',
 'chunk-trailer-lf':_TE+b'2\r\nOK\r\n0\r\nX-T: 1\n\n',
 'eof-in-headers':_OK+b'Content-Length: 2\r\n',
 'eof-in-chunk-size':_TE+b'2\r\nOK\r\n',
 'eof-before-chunk-crlf':_TE+b'2\r\nOK',
 'eof-in-trailers':_TE+b'2\r\nOK\r\n0\r\nX-T: 1\r\n',
 'status-lf-only':b'HTTP/1.1 200 OK\nContent-Length: 2\nConnection: close\n\nOK',
 'status-mixed-lf':b'HTTP/1.1 200 OK\r\nContent-Length: 2\nConnection: close\r\n\nOK',
 'status-trailing-space':b'HTTP/1.1 200 \r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'reason-absent':b'HTTP/1.1 200\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'reason-latin1':b'HTTP/1.1 200 Caf\xe9\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'reason-control':b'HTTP/1.1 200 A\x01B\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'info-lf':b'HTTP/1.1 103 Early\nLink: x\n\nHTTP/1.1 200 OK\nContent-Length: 2\n\nOK',
}

def response(row,head=False):
 if row['mode']=='empty':return b''
 if row['mode']=='raw':return row['raw']
 status=row.get('status',200);body=row['body'];mode=row['mode']
 prefix=b'HTTP/1.1 103 Early Hints\r\nLink: </hint>\r\n\r\n' if mode=='info' else b''
 data=f'HTTP/1.1 {status} Test\r\nX-Fixture: fixed\r\n'.encode()
 if mode=='chunked':data+=b'Transfer-Encoding: chunked\r\n'
 elif mode!='close':data+=f'Content-Length: {10 if mode=="truncated" else len(body)}\r\n'.encode()
 data+=b'Connection: close\r\n\r\n'
 if head:return prefix+data
 if mode=='chunked':
  step=row['chunk']
  for i in range(0,len(body),step):
   chunk=body[i:i+step];data+=f'{len(chunk):x};test=1\r\n'.encode()+chunk+b'\r\n'
  data+=b'0\r\n'+(b'X-Trailer: done\r\n' if row.get('trailers') else b'')+b'\r\n'
 else:data+=body
 return prefix+data

class Fixture:
 def __init__(self,row):
  self.row=row;self.request=b'';self.error=None
  self.sock=socket.socket();self.sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);self.sock.bind(('127.0.0.1',PORT));self.sock.listen(1);self.sock.settimeout(5)
  self.thread=threading.Thread(target=self.serve,daemon=True);self.thread.start()
 def serve(self):
  try:
   c,_=self.sock.accept()
   with c:
    c.settimeout(5)
    while b'\r\n\r\n' not in self.request:
     b=c.recv(4096)
     if not b:raise RuntimeError('incomplete request')
     self.request+=b
     if len(self.request)>65536:raise RuntimeError('oversized request')
    c.sendall(response(self.row,self.request.startswith(b'HEAD ')))
  except (BrokenPipeError,ConnectionResetError):pass
  except Exception as e:self.error=repr(e)
  finally:self.sock.close()
 def close(self):
  self.thread.join(7)
  if self.thread.is_alive():raise RuntimeError('fixture did not terminate')
  if self.error:raise RuntimeError(self.error)

def execute(binary,row,base):
 work=base/row['name'];work.mkdir(parents=True);(work/'home').mkdir()
 for name,data in row.get('inputs',{}).items():(work/name).write_bytes(data)
 alias=work/'curl';alias.symlink_to(pathlib.Path(binary).resolve())
 env={'PATH':'/usr/bin:/bin','HOME':str(work/'home'),'CURL_HOME':str(work/'home'),'XDG_CONFIG_HOME':str(work/'home'),'SHELL':'/bin/sh','LC_ALL':'C',**{k:'' for k in ['http_proxy','https_proxy','all_proxy','no_proxy','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY']}}
 url=f'http://127.0.0.1:{PORT}'+row.get('path','/case/'+row['name'])
 f=Fixture(row)
 try:p=subprocess.run([str(alias),'-q','-sS','--http1.1',*row['args'],url],cwd=work,env=env,input=b'',stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
 finally:f.close()
 files={p.name:p.read_bytes().hex() for p in work.iterdir() if p.is_file() and not p.is_symlink()}
 request=f.request.replace(b'User-Agent: howl/0.1.0\r\n',b'User-Agent: curl/8.23.0\r\n')
 return dict(stdout=p.stdout.hex(),stderr=p.stderr.hex(),status=p.returncode,files=files,request=request.hex())

def run(binary,reference=None,capture=None,only=None):
 selected=[r for r in cases() if only is None or r['name']==only]
 if not selected:raise SystemExit('no such case')
 (ROOT/'target').mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='oracle-',dir=ROOT/'target') as d:
  base=pathlib.Path(d);have={r['name']:execute(binary,r,base) for r in selected}
 identity={'source':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'pin':hashlib.sha256((ROOT/'howl-oracle.toml').read_bytes()).hexdigest(),'cases':have}
 if capture:pathlib.Path(capture).write_text(json.dumps(identity,sort_keys=True)+'\n')
 if reference:
  expected=json.loads(pathlib.Path(reference).read_text())
  if expected['source']!=identity['source']:raise SystemExit('fixture changed since oracle capture')
  if expected.get('pin')!=identity['pin']:raise SystemExit('oracle pin changed since capture')
  fail=[]
  for name,value in have.items():
   if expected['cases'].get(name)!=value:
    fail.append(name);print('FAIL '+name,flush=True)
    (ROOT/'target'/('diff-'+name+'.json')).write_text(json.dumps({'expected':expected['cases'].get(name),'actual':value},indent=2))
   else:print('PASS '+name,flush=True)
  print(f'{len(have)-len(fail)} agree / {len(fail)} differ / see tests/not-yet.txt')
  if fail:raise SystemExit(1)
 return identity
