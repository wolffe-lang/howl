#!/usr/bin/env python3
"""-X / --request: the method word, sent verbatim, and its write-out."""

def R(status=200,body=b'OK',hdrs=(),close=True,reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 h+=b'Content-Length: %d\r\n'%len(body)
 if close:h+=b'Connection: close\r\n'
 return h+b'\r\n'+body

def HA(status=200,body=b'OK'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body);return r[:len(r)-len(body)] if method=='HEAD' else r
 return step

def cases():
 rows=[]
 for name,args in [('delete',['-X','DELETE']),('patch',['-X','PATCH']),('lower',['-X','get']),('space',['-X','A B']),
                   ('post-nodata',['-X','POST']),('put-nodata',['-X','PUT']),('options',['-X','OPTIONS']),('post-I',['-X','POST','-I']),
                   ('repeat',['-X','PUT','-X','DELETE']),('long',['--request','PROPFIND']),('tab',['-X','G\tET']),
                   ('w',['-X','DELETE','-w','\n%{method}']),('attached',['-XDELETE']),('w-X-I',['-X','PATCH','-I','-w','\n%{method}']),
                   ('w-default',['-w','\n%{method}']),('w-I',['-I','-w','\n%{method}'])]:
  rows.append(dict(name='method-'+name,args=args,script=[HA()]))
 rows.append(dict(name='method-empty',args=['-X',''],script=[]))
 rows.append(dict(name='method-missing-arg',args=['-X'],urls=[],script=[]))
 rows.append(dict(name='method-head-X-body',args=['-X','HEAD'],script=[R()]))
 rows.append(dict(name='method-head-X-headresponse',args=['-X','HEAD'],script=[b'HTTP/1.1 200 Test\r\nContent-Length: 2\r\nConnection: close\r\n\r\n']))
 return rows
