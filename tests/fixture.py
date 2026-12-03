#!/usr/bin/env python3
"""Loopback-only scripted HTTP/1 fixture and immutable byte captures.

Rows live in case families, `tests/cases/<family>.py`, each with `cases()`.
A row without a `script` is served by `Fixture`: one connection, one request,
one literal reply built by `response()`. A row with a `script` is served by
`Server`: listeners on 127.0.0.1:18780 and :18781 share one ordered list of
steps, one per request in arrival order, and every request is recorded raw
with its listener and connection. Each family has its own capture, whose
identity is this file's digest, the family file's digest and the oracle pin.
"""
import hashlib,importlib.util,json,os,pathlib,re,socket,struct,subprocess,tempfile,threading,time
ROOT=pathlib.Path(__file__).resolve().parent.parent
PORT=18780
UMASK=0o022
CASES=ROOT/'tests/cases'
PREFIX=['-q','-sS','--http1.1']
# URL spellings for scripted rows. `localhost` is another host for redirect
# origin rules; it reaches the same 127.0.0.1 listener (::1 is refused at once).
ORIGINS={'{A}':'http://127.0.0.1:18780','{B}':'http://127.0.0.1:18781','{L}':'http://localhost:18780','{R}':'http://127.0.0.1:18782','{H}':'http://127.0.0.1:18783'}
LISTEN={'A':('127.0.0.1',18780),'B':('127.0.0.1',18781)}
PROXIES=['http_proxy','https_proxy','all_proxy','no_proxy','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY']

def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def families():
 """Family name -> module, in sorted order; `first_light.py` is `first-light`."""
 out={}
 for p in sorted(CASES.glob('*.py')):
  spec=importlib.util.spec_from_file_location('howl_cases_'+p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  out[p.stem.replace('_','-')]=m
 return out

def family_path(name):return CASES/(name.replace('-','_')+'.py')

def cases(family=None):
 rows=[]
 for name,m in families().items():
  if family is None or name==family:rows+=[dict(r,family=name) for r in m.cases()]
 return rows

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
  if self.thread.is_alive():raise RuntimeError('fixture thread did not stop')
  if self.error:raise RuntimeError(self.error)

def body_record(b):
 return b.hex() if len(b)<=4096 else {'len':len(b),'sha256':hashlib.sha256(b).hexdigest()}

class Connection:
 """One accepted socket with a read buffer, so pipelined bytes are never lost."""
 def __init__(self,sock):self.sock=sock;self.buf=b''
 def more(self):
  b=self.sock.recv(65536)
  if not b:raise EOFError
  self.buf+=b
 def take(self,n):
  while len(self.buf)<n:self.more()
  out,self.buf=self.buf[:n],self.buf[n:];return out
 def line(self):
  while b'\r\n' not in self.buf:
   self.more()
   if len(self.buf)>65536:raise RuntimeError('oversized line')
  i=self.buf.index(b'\r\n')+2;out,self.buf=self.buf[:i],self.buf[i:];return out

class Server:
 """Scripted listeners. A step is reply bytes, a callable (method, target,
 lower-case header dict) returning a step, or a dict with `send` (bytes),
 `keep` (serve the next request on this connection), `expect` (`continue`:
 send 100 then read the body; `ignore`: read the body without a 100; `final`:
 reply before reading the body), `stray` (bytes no request asked for, sent
 after the reply in the same write, the two at most STRAY_WRITE bytes; a
 later request on that connection is a fixture error, since the client read
 the stray bytes as the start of its next reply) and `ops` (`('send',b)`,
 `('sleep',s)`, `('hold',)` until the client closes, `('reset',)`). Without
 `keep` the server half-closes after its reply and drains what the client
 still sends."""
 def __init__(self,script,held=False):
  for step in script:
   if isinstance(step,dict):stray_fits(step)
  self.script=list(script);self.lock=threading.Lock();self.requests=[];self.errors=[];self.unscripted=0;self.conns=0
  self.stop=threading.Event();self.threads=[];self.socks=[];self.fillers=[]
  for name,addr in LISTEN.items():
   s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(addr);s.listen(16);s.settimeout(.05);self.socks.append(s)
   t=threading.Thread(target=self.accept,args=(name,s),daemon=True);t.start();self.threads.append(t)
  if held:
   # Fill a listener we never accept from: a further dial must wait, on loopback.
   addr=('127.0.0.1',18783)
   s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(addr);s.listen(1);self.socks.append(s)
   for _ in range(16):
    c=socket.socket();c.settimeout(.1);self.fillers.append(c)
    try:c.connect(addr)
    except socket.timeout:break
   else:raise RuntimeError('could not fill held listener queue')
 def accept(self,name,s):
  while not self.stop.is_set():
   try:c,_=s.accept()
   except socket.timeout:continue
   except OSError:return
   with self.lock:cid=self.conns;self.conns+=1
   t=threading.Thread(target=self.serve,args=(name,cid,c),daemon=True);t.start()
   with self.lock:self.threads.append(t)
 def next(self,req):
  with self.lock:
   self.requests.append(req)
   if self.script:return self.script.pop(0)
   self.unscripted+=1
  return b'HTTP/1.1 599 Unscripted\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'
 def serve(self,name,cid,sock):
  c=Connection(sock);strayed=False
  try:
   sock.settimeout(10)
   while True:
    try:
     while b'\r\n\r\n' not in c.buf:
      c.more()
      if len(c.buf)>1<<20:raise RuntimeError('oversized request head')
    except EOFError:return
    head,c.buf=c.buf.split(b'\r\n\r\n',1);head+=b'\r\n\r\n'
    lines=head[:-4].split(b'\r\n');first=lines[0].split(b' ')
    fields={}
    for x in lines[1:]:
     k,_,v=x.partition(b':');fields[k.strip().lower()]=v.strip()
    req={'listener':name,'conn':cid,'head':head}
    if strayed:
     self.errors.append('request on a connection that carried stray bytes');return
    step=self.next(req)
    if callable(step):step=step(first[0].decode('latin1'),first[1].decode('latin1') if len(first)>1 else '',fields)
    if isinstance(step,bytes):step={'send':step}
    stray_fits(step);strayed='stray' in step
    chunked=b'chunked' in fields.get(b'transfer-encoding',b'').lower()
    length=int(fields[b'content-length']) if fields.get(b'content-length',b'').isdigit() else 0
    expect=fields.get(b'expect',b'').lower()==b'100-continue';mode=step.get('expect','continue')
    body=b''
    if not step.get('nobody') and not (expect and mode=='final'):
     if expect and mode=='continue' and (chunked or length):sock.sendall(b'HTTP/1.1 100 Continue\r\n\r\n')
     try:
      if chunked:
       while True:
        ln=c.line();body+=ln;size=int(ln.split(b';')[0].strip() or b'0',16)
        if size==0:
         while True:
          t=c.line();body+=t
          if t==b'\r\n':break
         break
        body+=c.take(size+2)
      elif length:body=c.take(length)
     except EOFError:req['eof']=True
    req['body']=body
    ops=ops_of(step)
    for op in ops:
     if op[0]=='send':sock.sendall(op[1])
     elif op[0]=='sleep':self.stop.wait(op[1])
     elif op[0]=='drip':
      for _ in range(op[3]):
       if self.stop.is_set():return
       sock.sendall(op[1])
       if self.stop.wait(op[2]):return
     elif op[0]=='hold-noread':self.stop.wait(30);return
     elif op[0]=='hold':
      try:
       while not self.stop.is_set() and sock.recv(65536):pass
      except OSError:pass
      return
     elif op[0]=='reset':sock.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,struct.pack('ii',1,0));return
    if step.get('keep'):continue
    try:
     sock.shutdown(socket.SHUT_WR);sock.settimeout(2)
     while sock.recv(65536):pass
    except OSError:pass
    return
  except (BrokenPipeError,ConnectionResetError):pass
  except Exception as e:self.errors.append(repr(e))
  finally:sock.close()
 def close(self):
  self.stop.set()
  for s in self.socks+self.fillers:s.close()
  with self.lock:threads=list(self.threads)
  for t in threads:t.join(12)
  if any(t.is_alive() for t in threads):raise RuntimeError('fixture thread did not stop')
  if self.errors:raise RuntimeError('; '.join(self.errors))
  return {'requests':self.requests,'unscripted':self.unscripted,'unused':len(self.script)}

# A step's reply and its stray bytes go in one write this small, far below the
# loopback MTU (65536 on Linux, 16384 on macOS), so they arrive together.
STRAY_WRITE=512

def stray_fits(step):
 if 'stray' in step and len(step.get('send',b''))+len(step['stray'])>STRAY_WRITE:
  raise ValueError('a step with stray bytes must fit one %d-byte write'%STRAY_WRITE)

def ops_of(step):
 """A step's operations: its reply with any stray bytes as one write, then its
 own `ops`."""
 return ([('send',step['send']+step.get('stray',b''))] if 'send' in step else [])+list(step.get('ops',[]))

def expand(text):
 for k,v in ORIGINS.items():text=text.replace(k,v)
 return text

def plan(binary,row,work):
 """argv and environment for one scripted row: an explicit command, a scratch
 HOME, SHELL=/bin/sh and every proxy variable set empty. `env` may override
 HOME, CURL_HOME and XDG_CONFIG_HOME (a relative value keeps paths printed in
 diagnostics the same on every host) or remove one with None."""
 home=str(work/'home')
 env={'PATH':'/usr/bin:/bin','HOME':home,'CURL_HOME':home,'XDG_CONFIG_HOME':home,'SHELL':'/bin/sh','LC_ALL':'C',**{k:'' for k in PROXIES}}
 for k,v in row.get('env',{}).items():
  if k not in ('HOME','CURL_HOME','XDG_CONFIG_HOME'):raise ValueError('only the home variables may be overridden')
  if v is None:env.pop(k,None)
  else:env[k]=v
 urls=row.get('urls',['{A}/case/'+row['name']])
 argv=[str(work/'curl'),*row.get('prefix',PREFIX),*[expand(a) for a in row.get('args',[])],*[expand(u) for u in urls]]
 return argv,env

def tree(work):
 out={}
 for p in sorted(work.rglob('*')):
  rel=str(p.relative_to(work))
  if rel=='curl':continue
  mode=oct(p.lstat().st_mode&0o7777)
  if p.is_symlink():out[rel]={'link':os.readlink(p)}
  elif p.is_dir():out[rel]={'dir':mode}
  else:out[rel]={'mode':mode,'bytes':body_record(p.read_bytes())}
 return out

def substitute(head):return head.replace(b'User-Agent: howl/0.1.0\r\n',b'User-Agent: curl/8.23.0\r\n')

def timeout_bytes(row,stderr):
 """Only named duration fields are structural. Every occurrence must be inside
 its row's [limit, limit + 1000] band; all other bytes remain literal."""
 if 'limits' in row:
  pattern=rb'(?m)^curl: \(28\) (?:Operation|Connection) timed out after ([0-9]+) milliseconds(?= with |$)'
  matches=list(re.finditer(pattern,stderr));limits=row['limits']
  if len(matches)!=len(limits):raise ValueError('timeout duration count differs')
  for match,limit in zip(matches,limits):
   if not limit<=int(match[1])<=limit+1000:raise ValueError('timeout duration outside row band')
  for match in reversed(matches):stderr=stderr[:match.start(1)]+b'N'+stderr[match.end(1):]
 if row.get('refusal'):
  pattern=rb'(?m)^curl: \(7\) Failed to connect to 127\.0\.0\.1:18782 after ([0-9]+) ms: Could not connect to server$'
  matches=list(re.finditer(pattern,stderr))
  if len(matches)!=1 or not 0<=int(matches[0][1])<=10000:raise ValueError('refusal duration outside row band')
  match=matches[0];stderr=stderr[:match.start(1)]+b'N'+stderr[match.end(1):]
 return stderr

def execute_script(binary,row,work):
 for name,data in row.get('inputs',{}).items():
  p=work/name;p.parent.mkdir(parents=True,exist_ok=True)
  if data is None:p.mkdir(exist_ok=True)
  else:p.write_bytes(data)
 argv,env=plan(binary,row,work)
 server=Server(row['script'],held=row.get('held',False))
 try:p=subprocess.run(argv,cwd=work,env=env,input=row.get('stdin',b''),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=row.get('timeout',10))
 finally:seen=server.close()
 requests=[{'listener':r['listener'],'conn':r['conn'],'head':substitute(r['head']).hex(),'body':body_record(r['body'])} for r in seen['requests']]
 result=dict(stdout=p.stdout.hex(),stderr=p.stderr.hex(),status=p.returncode,files=tree(work),requests=requests,unscripted=seen['unscripted'],unused=seen['unused'])
 if 'limits' in row or row.get('refusal'):
  # Keep actual measured stderr as evidence, never as a nondeterministic capture key.
  log=ROOT/'target/timeout-durations.jsonl';log.parent.mkdir(exist_ok=True)
  with log.open('a') as out:out.write(json.dumps(dict(name=row['name'],binary=str(binary),stderr=p.stderr.hex()))+'\n')
  try:result['stderr']=timeout_bytes(row,p.stderr).hex()
  except ValueError as e:result['duration_error']=str(e)
 return result

def folder(name):
 """The file-system name for row `name`: the name, a dot and the first eight
 hex digits of its sha256, so two names that differ only in letter case never
 share a directory or file where the file system ignores case (hosted macOS)."""
 return name+'.'+hashlib.sha256(name.encode()).hexdigest()[:8]

def execute(binary,row,base):
 """Run one row under umask 022, or the row's own `umask`, for the fixture's
 own directories and inputs and for the client, which inherits it: captures
 record modes, so they must not depend on the runner's umask. The caller's
 umask is restored after."""
 before=os.umask(row.get('umask',UMASK))
 try:return execute_row(binary,row,base)
 finally:os.umask(before)

def execute_row(binary,row,base):
 work=base/folder(row['name']);work.mkdir(parents=True);(work/'home').mkdir()
 alias=work/'curl';alias.symlink_to(pathlib.Path(binary).resolve())
 if 'script' in row:return execute_script(binary,row,work)
 for name,data in row.get('inputs',{}).items():(work/name).write_bytes(data)
 env={'PATH':'/usr/bin:/bin','HOME':str(work/'home'),'CURL_HOME':str(work/'home'),'XDG_CONFIG_HOME':str(work/'home'),'SHELL':'/bin/sh','LC_ALL':'C',**{k:'' for k in PROXIES}}
 url=f'http://127.0.0.1:{PORT}'+row.get('path','/case/'+row['name'])
 f=Fixture(row)
 try:p=subprocess.run([str(alias),*PREFIX,*row['args'],url],cwd=work,env=env,input=b'',stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
 finally:f.close()
 files={p.name:p.read_bytes().hex() for p in work.iterdir() if p.is_file() and not p.is_symlink()}
 return dict(stdout=p.stdout.hex(),stderr=p.stderr.hex(),status=p.returncode,files=files,request=substitute(f.request).hex())

def identity(family):
 return {'server':digest(__file__),'cases':digest(family_path(family)),'pin':digest(ROOT/'howl-oracle.toml')}

def run(binary,reference=None,capture=None,only=None,family=None):
 """Run one family (or the family holding row `only`). `capture` and
 `reference` name capture files; a reference must carry this identity."""
 if only is not None:
  owner=[r['family'] for r in cases() if r['name']==only]
  if not owner:raise SystemExit('no such case')
  family=owner[0]
 if family is None:raise SystemExit('a family is required')
 selected=[r for r in cases(family) if only is None or r['name']==only]
 if not selected:raise SystemExit('no such case')
 (ROOT/'target').mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='oracle-',dir=ROOT/'target') as d:
  base=pathlib.Path(d);have={r['name']:execute(binary,r,base) for r in selected}
 ident=identity(family);captured={'family':family,'identity':ident,'cases':have}
 if capture:
  bad=[name for name,value in have.items() if value.get('duration_error')]
  if bad:
   for name in bad:print('FAIL '+name+' '+have[name]['duration_error'],flush=True)
   raise SystemExit(1)
  pathlib.Path(capture).parent.mkdir(parents=True,exist_ok=True);pathlib.Path(capture).write_text(json.dumps(captured,sort_keys=True)+'\n')
 if reference:
  expected=json.loads(pathlib.Path(reference).read_text())
  for key,message in [('server','fixture server changed since oracle capture'),('cases','case family changed since oracle capture'),('pin','oracle pin changed since capture')]:
   if expected.get('identity',{}).get(key)!=ident[key]:raise SystemExit(message)
  fail=[]
  for name,value in have.items():
   if expected['cases'].get(name)!=value:
    fail.append(name);print('FAIL '+name,flush=True)
    (ROOT/'target'/('diff-'+folder(name)+'.json')).write_text(json.dumps({'expected':expected['cases'].get(name),'actual':value},indent=2))
   else:print('PASS '+name,flush=True)
  print(f'{family}: {len(have)-len(fail)} agree / {len(fail)} differ / see tests/not-yet.txt')
  if fail:raise SystemExit(1)
 return captured
