#!/usr/bin/env python3
"""-e / --referer, with and without ;auto, alone and across redirects."""

def R(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def HA(status=200,body=b'OK',hdrs=()):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

def RD(loc,code=302):return HA(code,b'',[(b'Location',loc)])

def cases():
 rows=[]
 for name,args,script,urls in [
   ('basic',['-e','http://ref.test/'],[HA()],None),('empty',['-e',''],[HA()],None),
   ('auto-only',['-e',';auto'],[HA()],None),
   ('auto-L',['-e',';auto','-L'],[RD(b'/end'),HA(body=b'end')],['{A}/start?q=1#frag']),
   ('url-auto-L',['-e','http://ref.test/;auto','-L'],[RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('H-override',['-e','http://a/','-H','Referer: http://b/'],[HA()],None),
   ('H-remove',['-e','http://a/','-H','Referer:'],[HA()],None),
   ('w',['-e','http://ref.test/','-w','\n%{referer}'],[HA()],None),
   ('w-auto',['-e',';auto','-L','-w','\n%{referer}'],[RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('w-auto-noL',['-e',';auto','-w','\n[%{referer}]'],[HA()],None),
   ('w-none',['-w','\n[%{referer}]'],[HA()],None),
   ('w-url-auto',['-e','http://ref.test/;auto','-L','-w','\n%{referer}'],[RD(b'/m'),RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('garbage',['-e','not a url'],[HA()],None),
   ('L-noauto',['-e','http://ref.test/','-L'],[RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('auto-cross',['-e',';auto','-L'],[RD(b'http://localhost:18780/end'),HA(body=b'end')],['{A}/start']),
   ('auto-port',['-e',';auto','-L'],[RD(b'http://127.0.0.1:18781/end'),HA(body=b'end')],['{A}/start']),
   ('order',['-e','http://ref.test/','-H','X-A: 1','-A','ua'],[HA()],None),
   ('order-post',['-e','http://ref.test/','-d','a','-H','X-A: 1'],[HA()],None),
   ('long',['--referer','http://ref.test/'],[HA()],None),
   ('attached',['-ehttp://ref.test/'],[HA()],None),
   ('auto-chain',['-e',';auto','-L'],[RD(b'/m'),RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('auto-suffix-mid',['-e','http://r/;autox'],[HA()],None),
   ('auto-twice',['-e','http://r/;auto;auto'],[HA()],None),
   ('post-auto',['-e',';auto','-L','-d','a'],[RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('auto-fragment-location',['-e',';auto','-L'],[RD(b'/m#f'),RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('auto-two-urls',['-e',';auto','-L'],[RD(b'/end1'),HA(body=b'1'),RD(b'/end2'),HA(body=b'2')],['{A}/one','{A}/two']),
   ('auto-H-override',['-e',';auto','-L','-H','Referer: http://fixed/'],[RD(b'/end'),HA(body=b'end')],['{A}/start']),
   ('last-wins',['-e','http://one/','-e','http://two/'],[HA()],None),
   ('I',['-e','http://ref.test/','-I'],[HA()],None)]:
  row=dict(name='ref-'+name,args=args,script=script)
  if urls is not None:row['urls']=urls
  rows.append(row)
 rows.append(dict(name='ref-missing-arg',args=['-e'],urls=[],script=[]))
 return rows
