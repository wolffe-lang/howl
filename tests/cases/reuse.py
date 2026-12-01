#!/usr/bin/env python3
"""Connection reuse: a reply that leaves its connection open lets the next
request on the same host spelling and port use it, across URLs, option
groups, globs, redirects, retries and the 417 resend; %{num_connects} counts
only the connections a transfer opened itself. Six rows are ported from the
first measurement of the pinned oracle (their stage names kept), the rest
from the reuse measurement (reuse-*)."""

def R(status=200,body=b'OK',hdrs=(),close=True,reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\n'%len(body)+(b'Connection: close\r\n' if close else b'')+b'\r\n'+body

def keep(reply,stray=b''):return dict({'send':reply,'keep':True},**({'stray':stray} if stray else {}))

ONE,TWO='{A}/one','{A}/two'
W=['-w','%{num_connects}\n']
K1=keep(R(body=b'1',close=False))
R2=R(body=b'2')
BIG=b'x'*1048577

def moved(body=b'',close=False):return R(302,body,[(b'Location',b'/end')],close=close,reason=b'Moved')

def cases():
 rows=[]
 def row(name,args,urls,script,**kw):rows.append(dict(name=name,args=args,urls=urls,script=script,**kw))
 # The first measurement's rows.
 row('multi-two-urls-keepalive',W,['{A}/one.txt','{A}/two.txt'],[K1,R2])
 row('redir-keepalive',['-L','-w','\n%{num_connects}'],['{A}/start'],[keep(moved()),R(body=b'end')])
 row('redir-keepalive-port',['-L','-w','\n%{num_connects}'],['{A}/start'],
     [keep(R(302,b'',[(b'Location',b'http://127.0.0.1:18781/end')],close=False,reason=b'Moved')),R(body=b'end')])
 row('redir-keepalive-body',['-L','-w','\n%{num_connects}'],['{A}/start'],[keep(moved(b'moved-body')),R(body=b'end')])
 row('retry-keepalive',['--retry','1','-w','\n%{num_connects}'],['{A}/x'],[keep(R(503,b'bad',close=False)),R(body=b'good')])
 row('expect-final-417-keep',['-T','big','-w','\n%{size_upload} %{http_code} %{num_connects}'],['{A}/x'],
     [{'expect':'final','send':R(417,b'no',close=False),'keep':True},{'expect':'continue','send':R()}],inputs={'big':BIG})
 # Which replies leave the connection open: the framing, the version and the
 # Connection field decide; a request's own Connection: close does not.
 row('reuse-chunked',W,[ONE,TWO],[keep(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n1\r\n1\r\n0\r\n\r\n'),R2])
 row('reuse-close-delimited',W,[ONE,TWO],[{'send':b'HTTP/1.1 200 OK\r\n\r\n1'},R2])
 row('reuse-http10-plain',W,[ONE,TWO],[keep(b'HTTP/1.0 200 OK\r\nContent-Length: 1\r\n\r\n1'),R2])
 row('reuse-http10-keepalive',W,[ONE,TWO],[keep(b'HTTP/1.0 200 OK\r\nConnection: keep-alive\r\nContent-Length: 1\r\n\r\n1'),R2])
 row('reuse-http11-keepalive',W,[ONE,TWO],[keep(R(body=b'1',hdrs=[(b'Connection',b'keep-alive')],close=False)),R2])
 row('reuse-http11-close',W,[ONE,TWO],[keep(R(body=b'1')),R2])
 row('reuse-close-case',W,[ONE,TWO],[keep(R(body=b'1',hdrs=[(b'Connection',b'CLOSE')],close=False)),R2])
 row('reuse-204',W,[ONE,TWO],[keep(b'HTTP/1.1 204 No Content\r\n\r\n'),R2])
 row('reuse-request-close',['-H','Connection: close',*W],[ONE,TWO],[K1,R2])
 row('reuse-head',['-I',*W],[ONE,TWO],[keep(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n'),
     b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n'])
 row('reuse-fail-404',['-f',*W],[ONE,TWO],[keep(R(404,b'nf',close=False)),R2])
 # The key is the URL's host spelling and port.
 row('reuse-localhost',W,[ONE,'{L}/two'],[K1,R2])
 row('reuse-other-port',W,[ONE,'{B}/two'],[K1,R2])
 # A kept connection the server has closed, or that holds stray bytes, is
 # not used; one that dies after the request is sent gets the request again
 # on a new connection, silently.
 row('reuse-half-close',W,[ONE,TWO],[{'send':R(body=b'1',close=False)},R2])
 row('reuse-stray',W,[ONE,TWO],[keep(R(body=b'1',close=False),b'junk'),R2])
 row('reuse-dies-close',W,[ONE,TWO],[K1,{},R2])
 row('reuse-dies-reset',W,[ONE,TWO],[K1,{'ops':[('reset',)]},R2])
 # Every way a later request comes about.
 row('reuse-post',['-d','a',*W],[ONE,TWO],[K1,R2])
 row('reuse-glob',W,['{A}/{one,two}'],[K1,R2])
 row('reuse-next',[*W,ONE,'--next','-sS','--http1.1',*W],[TWO],[K1,R2])
 row('reuse-redirect-big-body',['-L',*W],['{A}/start'],[keep(moved(b'x'*262144)),R(body=b'end')])
 row('reuse-redirect-chain-then-url',['-L',*W],['{A}/start',TWO],[keep(moved()),keep(R(body=b'end',close=False)),R2])
 row('reuse-retry-closed',['--retry','1',*W],['{A}/x'],[{'send':R(503,b'bad',close=False)},R(body=b'good')])
 return rows
