#!/usr/bin/env python3
"""-L / --location, --max-redirs and --post301/302/303, on closing connections."""

def enc(v):return v if isinstance(v,bytes) else v.encode('latin1')

def R(status=200,body=b'OK',hdrs=(),close=True,reason='Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,enc(reason))
 for k,v in hdrs:h+=enc(k)+b': '+enc(v)+b'\r\n'
 h+=b'Content-Length: %d\r\n'%len(body)
 if close:h+=b'Connection: close\r\n'
 return h+b'\r\n'+body

def HA(status=200,body=b'OK',hdrs=(),reason='Test'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs,True,reason);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

def RD(code,loc,body=b'',hdrs=()):return HA(code,body,[('Location',loc),*hdrs],'Moved')

# Locations are literal bytes; only args and urls expand placeholders.
A='http://127.0.0.1:18780';B='http://127.0.0.1:18781';L='http://localhost:18780';REFUSED='http://127.0.0.1:18782'
AUTH=['-H','Authorization: Bearer public-fixture-marker','-H','Cookie: fixture=public','-H','X-Public: yes','-A','agent/1']

def cases():
 rows=[]
 def row(name,args,urls,script,**kw):rows.append(dict(name=name,args=args,urls=urls,script=script,**kw))
 for m,a in [('get',[]),('post',['-d','a=b']),('put',['-T','up']),('head',['-I']),('delete',['-X','DELETE']),
             ('xpost',['-X','POST','-d','a=b']),('patch',['-X','PATCH','-d','a=b']),('get-data',['-G','-d','a=b'])]:
  for code in (301,302,303,307,308):
   row(f'redir-{m}-{code}',['-L',*a],['{A}/start'],[RD(code,'/end'),HA(body=b'end')],inputs={'up':b'xyz'})
 for n,a,code in [('post301-301',['--post301'],301),('post302-302',['--post302'],302),('post303-303',['--post303'],303),
                  ('post301-302',['--post301'],302),('post303-301',['--post303'],301)]:
  row('redir-'+n,['-L','-d','a=b',*a],['{A}/start'],[RD(code,'/end'),HA(body=b'end')])
 row('redir-post303-put',['-L','--post303','-T','up'],['{A}/start'],[RD(303,'/end'),HA(body=b'end')],inputs={'up':b'xyz'})
 for code in (300,304,305,306,309,399,201,200):
  row(f'redir-code-{code}',['-L','-w','\n%{num_redirects} %{redirect_url}'],['{A}/start'],[RD(code,'/end',body=b'first'),HA(body=b'end')])
 for n,loc in [('abs-same',A+'/b'),('rel-name','b'),('abs-path','/b'),('dotdot','../b'),('dot','./b'),('query','?q=1'),
               ('fragment','#frag'),('scheme-rel','//127.0.0.1:18781/b'),('space','/a b'),('utf8','/\xc3\xa9'),
               ('escape','/%41%2F'),('empty',''),('ws','  /b  '),('upper-scheme','HTTP://127.0.0.1:18780/b'),
               ('ftp','ftp://127.0.0.1:18780/x'),('bad-bracket','http://[bad/x'),('bad-port','http://127.0.0.1:99999/x'),
               ('no-path',A),('dotseg','/a/../b/./c'),('tab','/a\tb'),('frag-abs',A+'/b#f'),('host-B',B),('backslash','\\b'),
               ('control','/a\x01b'),('query-only-abs',A+'?q'),('unknown-scheme','foo://x/y'),('relative-query','b?x=1#y')]:
  row('loc-'+n,['-L','-w','\n%{num_redirects}|%{url_effective}'],['{A}/a/x?y=1'],[RD(302,loc),HA(body=b'end')])
  if n in ('rel-name','dotdot','query','fragment','space','utf8','empty','ws','no-path','tab','control','scheme-rel','backslash'):
   row('locw-'+n,['-w','%{redirect_url}'],['{A}/a/x?y=1'],[RD(302,loc)])
 row('loc-missing',['-L','-w','\n%{num_redirects}'],['{A}/x'],[R(302,b'moved')])
 row('loc-duplicate',['-L','-w','\n%{url_effective}'],['{A}/start'],[R(302,b'',[('Location','/first'),('Location','/second')]),HA(body=b'end')])
 row('loc-chain-relative',['-L','-w','\n%{url_effective}'],['{A}/a/x'],[RD(302,'b/'),RD(302,'../c'),HA(body=b'end')])
 loop=lambda n:[RD(302,'/loop')]*n
 for n,a,s in [('0',['--max-redirs','0'],loop(1)),('1-over',['--max-redirs','1'],loop(2)),('1-exact',['--max-redirs','1'],loop(1)),
               ('default-50',[],loop(50)),('default-51',[],loop(51)),('unlimited',['--max-redirs','-1'],loop(60)),
               ('neg2',['--max-redirs','-2'],loop(3)),('abc',['--max-redirs','abc'],[]),('big',['--max-redirs','99999999999'],loop(2)),
               ('w',['--max-redirs','1','-w','\n%{num_redirects} %{redirect_url} %{url_effective}'],loop(2))]:
  row('maxredirs-'+n,['-L',*a],['{A}/start'],s+[HA(body=b'end')])
 row('maxredirs-noL',['--max-redirs','0'],['{A}/start'],[RD(302,'/loop')])
 row('redir-i',['-L','-i'],['{A}/start'],[RD(302,'/end',body=b'moved-body'),HA(body=b'end')])
 row('redir-noL-body',[],['{A}/start'],[RD(302,'/end',body=b'moved-body')])
 row('redir-o',['-L','-o','out'],['{A}/start'],[RD(302,'/end',body=b'moved-body'),HA(body=b'end')])
 row('redir-D',['-L','-D','hdrs','-o','out'],['{A}/start'],[RD(302,'/end',body=b'moved-body'),HA(body=b'end')])
 row('redir-I',['-L','-I'],['{A}/start'],[RD(302,'/end'),HA(body=b'end')])
 row('redir-w',['-L','-w','\n%{num_redirects}|%{url_effective}|%{redirect_url}|%{http_code}|%{num_connects}|%{url}|%{size_download}|%{size_header}|%{num_headers}|%{method}'],
     ['{A}/start'],[RD(302,'/end',body=b'moved-body'),HA(body=b'end')])
 row('redir-noL-w',['-w','\n%{num_redirects}|%{url_effective}|%{redirect_url}'],['{A}/a/x'],[RD(302,'b')])
 row('redir-f-404',['-L','-f'],['{A}/start'],[RD(302,'/end'),HA(404,b'nf')])
 row('redir-f-302',['-f'],['{A}/start'],[RD(302,'/end',body=b'moved')])
 row('redir-chunked',['-L'],['{A}/start'],[b'HTTP/1.1 302 Moved\r\nLocation: /end\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n5\r\nmoved\r\n0\r\n\r\n',HA(body=b'end')])
 row('redir-close-delimited',['-L'],['{A}/start'],[b'HTTP/1.1 302 Moved\r\nLocation: /end\r\nConnection: close\r\n\r\nmoved',HA(body=b'end')])
 row('fwd-same-origin',['-L',*AUTH],['{A}/start'],[RD(302,A+'/end'),HA(body=b'end')])
 row('fwd-port',['-L',*AUTH],['{A}/start'],[RD(302,B+'/end'),HA(body=b'end')])
 row('fwd-host',['-L',*AUTH],['{A}/start'],[RD(302,L+'/end'),HA(body=b'end')])
 row('fwd-return',['-L',*AUTH],['{A}/start'],[RD(302,B+'/mid'),RD(302,A+'/end'),HA(body=b'end')])
 row('fwd-host-header',['-L','-H','Host: custom.test',*AUTH],['{A}/start'],[RD(302,'/end'),HA(body=b'end')])
 row('fwd-host-header-cross',['-L','-H','Host: custom.test'],['{A}/start'],[RD(302,B+'/end'),HA(body=b'end')])
 row('fwd-case-host',['-L',*AUTH],['http://LOCALHOST:18780/start'],[RD(302,L+'/end'),HA(body=b'end')])
 row('fwd-case-location',['-L',*AUTH],['{L}/start'],[RD(302,'http://LOCALHOST:18780/end'),HA(body=b'end')])
 row('fwd-post-307-host',['-L','-d','a=b'],['{A}/start'],[RD(307,L+'/end'),HA(body=b'end')])
 row('fwd-put-307-host',['-L','-T','up'],['{A}/start'],[RD(307,L+'/end'),HA(body=b'end')],inputs={'up':b'xyz'})
 row('replay-307-binary-stdin',['-L','--data-binary','@-'],['{A}/start'],[RD(307,'/end'),HA(body=b'end')],stdin=b'abc')
 for code in (302,307,308):
  row(f'replay-{code}-T-stdin',['-L','-T','-'],['{A}/start'],[RD(code,'/end'),HA(body=b'end')],stdin=b'xyz')
 row('replay-303-T-stdin',['-L','-T','-'],['{A}/start'],[RD(303,'/end'),HA(body=b'end')],stdin=b'xyz')
 row('redir-to-refused',['-L'],['{A}/start'],[RD(302,REFUSED+'/x')])
 row('redir-two-urls',['-L','-w','%{num_redirects} '],['{A}/one','{A}/two'],[RD(302,'/end1'),HA(body=b'1'),RD(302,'/end2'),HA(body=b'2')])
 row('redir-noL-location-header',['-i'],['{A}/start'],[RD(301,'/end',body=b'x')])
 row('redir-no-location-L',['-L'],['{A}/start'],[R(301,b'nolocation')])
 row('redir-1xx-then-302',['-L'],['{A}/start'],[b'HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 302 Moved\r\nLocation: /end\r\nContent-Length: 0\r\nConnection: close\r\n\r\n',HA(body=b'end')])
 row('redir-L-long',['--location'],['{A}/start'],[RD(302,'/end'),HA(body=b'end')])
 row('redir-L-bundled',['-sL'],['{A}/start'],[RD(302,'/end'),HA(body=b'end')])
 row('redir-missing-max',['-L','--max-redirs'],[],[])
 for n,v in [('neg1-w',['--max-redirs','-1','-w','\n%{num_redirects}']),('decimal',['--max-redirs','1.5'])]:
  row('maxredirs-'+n,['-L',*v],['{A}/start'],[RD(302,'/end'),HA(body=b'end')])
 return rows
