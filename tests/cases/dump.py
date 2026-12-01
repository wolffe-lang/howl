#!/usr/bin/env python3
"""-D: stdout, stderr, one file for every URL, truncation, empty replies, 1xx
blocks, and a file that cannot be created. The recorded rows are ported from
measurements of the pinned oracle; dump-missing-dir-warn from a probe of it."""

def R(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def HA(status=200,body=b'OK'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

ONE,TWO='{A}/one.txt','{A}/two.txt'
NP=['-q','--no-progress-meter','--http1.1']

def cases():
 rows=[]
 def row(name,args,script,urls=None,**kw):rows.append(dict(name=name,args=args,script=script,urls=urls or ['{A}/x'],**kw))
 row('dump-dash',['-D','-'],[R()])
 row('dump-percent',['-D','%'],[R()])
 row('dump-two-urls',['-D','h'],[R(body=b'1'),R(body=b'2')],[ONE,TWO])
 row('dump-existing',['-D','h'],[R()],inputs={'h':b'old-content-longer-than-new'*10})
 row('dump-I',['-D','h','-I'],[HA()])
 row('dump-empty-reply',['-D','h'],[{'ops':[]}])
 row('dump-dash-o',['-D','-','-o','f'],[R()])
 row('dump-info',['-D','h'],[b'HTTP/1.1 103 Early\r\nLink: x\r\n\r\nHTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK'])
 # A -D file that cannot be created stops before any request.
 row('dump-missing-dir-warn',['-D','a/h','-o','f'],[R()],prefix=NP)
 row('dump-missing-dir',['-D','a/h','-o','f'],[R()])
 row('dump-missing-dir-s',['-D','a/h','-o','f'],[R()],prefix=['-q','-s','--http1.1'])
 row('dump-missing-dir-two-urls',['-D','a/h'],[R(body=b'1'),R(body=b'2')],[ONE,TWO])
 return rows
