#!/usr/bin/env python3
"""-C/--continue-at and -r/--range. Every row is ported from a measurement of the
pinned oracle. Three rows whose reply is a 206 without Content-Range while
resuming, and a range with an upload, are not here: their outcome is an open
question, so tools/policy-test pins the oracle's bytes and howl refuses them by
name. Names stay distinct under case folding (C-head-I beside C-i, C-dump-D beside
C-d)."""

def R(status=200,body=b'OK',hdrs=(),close=True,cl=True,reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 if cl:h+=b'Content-Length: %d\r\n'%len(body)
 if close:h+=b'Connection: close\r\n'
 return h+b'\r\n'+body

def HA(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs,reason=reason);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

def RD(code,location,body=b''):return HA(code,body,[(b'Location',location)],reason=b'Moved')

def CR(value):return [(b'Content-Range',value)]

def ranged(full=b'abcdef'):
 """Serve the first range of a Range field from `full`: 206, or 416 past the
 end; the whole body, 200, without one."""
 def step(method,target,fields):
  rng=fields.get(b'range')
  if not rng or not rng.startswith(b'bytes='):return R(200,full)
  a,_,b=rng[6:].split(b',')[0].partition(b'-');n=len(full)
  if a==b'':lo,hi=max(0,n-int(b)),n-1
  else:lo=int(a);hi=int(b) if b else n-1
  hi=min(hi,n-1)
  if lo>=n or lo>hi:return R(416,b'',CR(b'bytes */%d'%n))
  return R(206,full[lo:hi+1],CR(b'bytes %d-%d/%d'%(lo,hi,n)))
 return step

F3={'f':b'abc'}
PARTIAL=lambda start,length,body:b'HTTP/1.1 206 Partial\r\nContent-Range: bytes %d-5/6\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%(start,length)+body

def cases():
 rows=[]
 def row(name,args,script,inputs=None,urls=None,**kw):
  rows.append(dict(name=name,args=args,script=script,inputs=inputs or {},urls=urls or ['{A}/x'],**kw))
 # -C - resumes from the output file's size; the reply decides what is written.
 row('C-206',['-C','-','-o','f'],[ranged()],F3)
 row('C-200-diff',['-C','-','-o','f'],[R(body=b'OK')],F3)
 row('C-200-same',['-C','-','-o','f'],[R(body=b'OK')],{'f':b'AB'})
 row('C-200-larger-local',['-C','-','-o','f'],[R(body=b'OK')],{'f':b'abcdefgh'})
 row('C-416',['-C','-','-o','f'],[R(416,b'',CR(b'bytes */6'))],{'f':b'abcdef'})
 row('C-416-mismatch',['-C','-','-o','f'],[R(416,b'',CR(b'bytes */6'))],F3)
 row('C-416-nocr',['-C','-','-o','f'],[R(416,b'')],{'f':b'abcdef'})
 row('C-416-body',['-C','-','-o','f'],[R(416,b'range-error',CR(b'bytes */6'))],{'f':b'abcdef'})
 row('C-no-file',['-C','-','-o','f'],[ranged()])
 row('C-stdout',['-C','-'],[ranged()])
 row('C-num',['-C','2','-o','f'],[ranged()],{'f':b'abcd'})
 row('C-num-stdout',['-C','2'],[ranged()])
 row('C-num-nofile',['-C','2','-o','f'],[ranged()])
 row('C-206-wrong',['-C','-','-o','f'],[R(206,b'abcdef',CR(b'bytes 0-5/6'))],F3)
 row('C-r-conflict',['-C','-','-r','0-1','-o','f'],[ranged()],F3)
 row('C-d',['-C','-','-d','a','-o','f'],[ranged()],F3)
 row('C-T',['-C','-','-T','up'],[R()],{'up':b'xyz'})
 row('C-retry',['-C','-','--retry','1','-o','f'],[R(503,b'bad'),ranged()],F3)
 row('C-redirect',['-C','-','-L','-o','f'],[RD(302,b'/end'),ranged()],F3)
 row('C-O',['-C','-','-O'],[ranged()],{'name.txt':b'abc'},urls=['{A}/name.txt'])
 row('C-parse-abc',['-C','abc'],[ranged()])
 row('C-parse-neg',['-C','-1'],[ranged()])
 row('C-w',['-C','-','-o','f','-w','%{size_download} %{http_code}'],[ranged()],F3)
 row('C-i',['-C','-','-o','f','-i'],[ranged()],F3)
 row('C-zero',['-C','0','-o','f'],[ranged()],F3)
 row('C-complete-200-empty',['-C','-','-o','f'],[R(200,b'')],{'f':b'abcdef'})
 row('C-long',['--continue-at','-','-o','f'],[ranged()],F3)
 row('C-chunked-206',['-C','-','-o','f'],[b'HTTP/1.1 206 Partial\r\nContent-Range: bytes 3-5/6\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n3\r\ndef\r\n0\r\n\r\n'],F3)
 row('C-206-cr-star-total',['-C','-','-o','f'],[R(206,b'def',CR(b'bytes 3-5/*'))],F3)
 # -r sends its value after bytes=; the reply is written as it comes.
 row('r-basic',['-r','0-1'],[ranged()])
 row('r-200',['-r','0-1'],[R(body=b'abcdef')])
 row('r-suffix',['-r','-2'],[ranged()])
 row('r-open',['-r','3-'],[ranged()])
 row('r-multi',['-r','0-0,-1'],[R(body=b'abcdef')])
 row('r-invalid',['-r','abc'],[R(body=b'abcdef')])
 row('r-reverse',['-r','5-2'],[R(body=b'abcdef')])
 row('r-empty',['-r',''],[R(body=b'abcdef')])
 row('r-single',['-r','1'],[R(body=b'abcdef')])
 row('r-o-existing',['-r','0-1','-o','f'],[ranged()],{'f':b'zzzzzz'})
 row('r-416',['-r','10-20'],[R(416,b'',CR(b'bytes */6'))])
 row('r-w',['-r','0-1','-w','\n%{size_download} %{http_code}'],[ranged()])
 row('r-twice',['-r','0-1','-r','2-3'],[ranged()])
 row('r-redirect',['-r','0-1','-L'],[RD(302,b'/end'),ranged()])
 row('r-f-416',['-r','10-20','-f'],[R(416,b'',CR(b'bytes */6'))])
 row('r-long',['--range','0-1'],[ranged()])
 row('r-spaces',['-r',' 0-1'],[ranged()])
 row('r-letters-dash',['-r','a-b'],[R(body=b'abcdef')])
 row('r-with-H',['-r','0-1','-H','Range: bytes=2-3'],[ranged()])
 row('r-I',['-r','0-1','-I'],[HA(206,b'ab',CR(b'bytes 0-1/6'))])
 row('r-retry',['-r','0-1','--retry','1'],[R(503,b'bad'),ranged()])
 # A partial body on a retry: -C - continues from the grown file.
 row('C-retry-partial',['-C','-','--retry','1','--retry-all-errors','-o','f'],[PARTIAL(3,3,b'd'),ranged()],F3)
 # Redirects to another host, the measured order of fields, and a range past the end.
 row('C-redirect-other-host',['-C','-','-L','-o','f'],[RD(302,b'http://localhost:18780/end'),ranged()],F3)
 row('r-redirect-other-host',['-r','0-1','-L'],[RD(302,b'http://localhost:18780/end'),ranged()])
 row('C-O-redirect',['-C','-','-O','-L'],[RD(302,b'/other.txt'),ranged()],{'name.txt':b'abc','other.txt':b'abcd'},urls=['{A}/name.txt'])
 row('C-e-order',['-C','-','-o','f','-e','http://ref.test/','-H','X-A: 1','-A','ua'],[ranged()],F3)
 row('r-e-order',['-r','0-1','-e','http://ref.test/','-H','X-A: 1','-A','ua'],[ranged()])
 row('C-num-larger',['-C','10','-o','f'],[ranged()],F3)
 # Option order, repeats and -C 0.
 row('r-then-C',['-r','0-1','-C','-','-o','f'],[ranged()],F3)
 row('r-C0',['-r','0-1','-C','0'],[ranged()])
 row('C0-d',['-C','0','-d','a'],[HA()])
 row('C0-T',['-C','0','-T','up'],[HA()],{'up':b'xyz'})
 row('C-twice',['-C','2','-C','-','-o','f'],[ranged()],F3)
 row('C-dash-then-num',['-C','-','-C','1','-o','f'],[ranged()],F3)
 row('C-head-I',['-C','-','-I','-o','f'],[HA(206,b'def',CR(b'bytes 3-5/6'))],F3)
 # Replies other than 206 and 416 while resuming: a length equal to the offset ends quietly.
 row('C-404',['-C','-','-o','f'],[R(404,b'nf')],F3)
 row('C-503',['-C','-','-o','f'],[R(503,b'bad')],F3)
 row('C-404-f',['-C','-','-f','-o','f'],[R(404,b'nf')],F3)
 row('C-404-stdout',['-C','2'],[R(404,b'nf')])
 row('C-empty-file',['-C','-','-o','f'],[ranged()],{'f':b''})
 row('C-num-retry-partial',['-C','2','--retry','1','--retry-all-errors','-o','f'],[PARTIAL(2,4,b'c'),ranged()],{'f':b'ab'})
 row('C-200-chunked',['-C','-','-o','f'],[b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n2\r\nOK\r\n0\r\n\r\n'],F3)
 row('C-200-close',['-C','-','-o','f'],[R(body=b'abc',cl=False)],F3)
 row('C-noL-302',['-C','-','-o','f'],[RD(302,b'/end',body=b'moved')],F3)
 row('C-redirect-body',['-C','-','-L','-o','f'],[RD(302,b'/end',body=b'moved'),ranged()],F3)
 # How a 206's Content-Range is read: only a start that parses and differs refuses it.
 row('C-206-cr-garbage',['-C','-','-o','f'],[R(206,b'def',CR(b'bytes abc'))],F3)
 row('C-206-cr-noprefix',['-C','-','-o','f'],[R(206,b'def',CR(b'3-5/6'))],F3)
 row('C-206-cr-upper',['-C','-','-o','f'],[R(206,b'def',CR(b'BYTES 3-5/6'))],F3)
 row('C-206-cr-short',['-C','-','-o','f'],[R(206,b'de',CR(b'bytes 3-4/6'))],F3)
 row('C-206-cr-two',['-C','-','-o','f'],[R(206,b'def',CR(b'bytes 3-5/6')+CR(b'bytes 0-5/6'))],F3)
 # Headers into the file, custom fields, -D and the write-out values.
 row('C-i-33',['-C','-','-i','-o','f'],[R(body=b'OK')],F3)
 row('C-i-416',['-C','-','-i','-o','f'],[R(416,b'',CR(b'bytes */6'))],{'f':b'abcdef'})
 row('C-H-range',['-C','-','-o','f','-H','Range: bytes=9-'],[ranged()],F3)
 row('C-H-range-empty',['-C','-','-o','f','-H','Range:'],[ranged()],F3)
 row('C-Host',['-C','-','-o','f','-H','Host: other.test'],[ranged()],F3)
 row('C-dump-D',['-C','-','-o','f','-D','h'],[ranged()],F3)
 row('C-w-416',['-C','-','-o','f','-w','%{size_download} %{http_code}'],[R(416,b'',CR(b'bytes */6'))],{'f':b'abcdef'})
 row('C-w-33',['-C','-','-o','f','-w','%{size_download} %{http_code}'],[R(body=b'OK')],F3)
 # -C values that are not a decimal offset, and -r values without a dash.
 for name,value in [('C-plus','+2'),('C-huge','99999999999999999999'),('C-space',' 2'),('C-empty',''),('C-suffix','2k')]:
  row(name,['-C',value],[ranged()])
 for name,value in [('r-digits','12'),('r-comma','1,2'),('r-dash-only','-')]:
  row(name,['-r',value],[R(body=b'abcdef')])
 return rows
