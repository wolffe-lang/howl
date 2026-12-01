#!/usr/bin/env python3
"""%{content_type}: trimmed, the last field winning, empty when absent, and the
final reply's after a redirect. Every row is ported from a measurement of the
pinned oracle. A redirect to a reply without Content-Type is a deliberate
difference: tools/policy-test pins the oracle's bytes beside howl's row."""

def R(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def HA(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs,reason);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

W=['-w','\n[%{content_type}]']
CT=lambda v:[(b'Content-Type',v)]

def cases():
 rows=[]
 def row(name,args,script,urls=None):rows.append(dict(name=name,args=args,script=script,urls=urls or ['{A}/x']))
 for n,v in [('plain',b'text/plain'),('params',b'text/html; charset=UTF-8'),('none',None),('empty',b''),('spaces',b'  text/a  ')]:
  row('ctype-'+n,W,[R(hdrs=[] if v is None else CT(v))])
 row('ctype-two',W,[R(hdrs=CT(b'a/b')+CT(b'c/d'))])
 row('ctype-redirect-final-ct',['-L',*W],[HA(302,b'',[(b'Location',b'/end')]+CT(b'r/r'),b'Moved'),HA(body=b'end',hdrs=CT(b'f/f'))],['{A}/start'])
 return rows
