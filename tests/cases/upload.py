#!/usr/bin/env python3
"""-T / --upload-file (PUT from a file or stdin) and Expect: 100-continue."""

def R(status=200,body=b'OK',close=True):
 return b'HTTP/1.1 %d Test\r\nContent-Length: %d\r\n%s\r\n'%(status,len(body),b'Connection: close\r\n' if close else b'')+body

def HA():
 def step(method,target,fields):
  r=R();return r[:-2] if method=='HEAD' else r
 return step

UP={'up':b'xyz'}
BIG=b'x'*1048577
WARN=['-q','--no-progress-meter','--http1.1']

def cases():
 rows=[]
 for name,args,path,inputs,stdin in [
   ('basic',['-T','up'],'/x',UP,b''),('dir-url',['-T','up'],'/dir/',UP,b''),('root-url',['-T','up'],'',UP,b''),
   ('slash-url',['-T','up'],'/',UP,b''),('subpath-file',['-T','sub/up'],'/dir/',{'sub/up':b'xyz'},b''),
   ('query-url',['-T','up'],'/dir/?q=1',UP,b''),('stdin',['-T','-'],'/x',{},b'xyz'),('stdin-empty',['-T','-'],'/x',{},b''),
   ('empty-file',['-T','empty'],'/x',{'empty':b''},b''),('missing',['-T','missing'],'/x',{},b''),
   ('X-post',['-T','up','-X','POST'],'/x',UP,b''),('head-conflict',['-T','up','-I'],'/x',UP,b''),
   ('data-conflict',['-d','a','-T','up'],'/x',UP,b''),('ct',['-T','up','-H','Content-Type: text/plain'],'/x',UP,b''),
   ('w',['-T','up','-w','\n%{size_upload} %{method}'],'/x',UP,b''),('G',['-T','up','-G'],'/x',UP,b''),
   ('long',['--upload-file','up'],'/x',UP,b''),('stdin-dir-url',['-T','-'],'/dir/',{},b'xyz'),
   ('fragment-url',['-T','up'],'/dir/#f',UP,b''),('encoded-name',['-T','a b%'],'/dir/',{'a b%':b'xyz'},b''),
   ('field-order',['-T','up','-H','X-B: 1','-A','ua'],'/x',UP,b'')]:
  rows.append(dict(name='put-'+name,args=args,urls=['{A}'+path],inputs=inputs,stdin=stdin,script=[HA()]))
 rows.append(dict(name='put-two-urls',args=['-T','up','{A}/one','-T','up2','{B}/two'],urls=[],inputs={'up':b'xyz','up2':b'abc'},script=[R(),R()]))
 rows.append(dict(name='put-one-T-two-urls',args=['-T','up'],urls=['{A}/one','{A}/two'],inputs=UP,script=[R(),R()]))
 big={'big':BIG}
 for name,args,inputs,stdin,step in [
   ('continue',['-T','big'],big,b'',{'expect':'continue','send':R()}),
   ('ignore',['-T','big'],big,b'',{'expect':'ignore','send':R()}),
   ('final-200',['-T','big','-w','\n%{size_upload} %{http_code}'],big,b'',{'expect':'final','send':R(200,b'early')}),
   ('final-417',['-T','big','-w','\n%{size_upload} %{http_code}'],big,b'',{'expect':'final','send':R(417,b'no')}),
   ('final-401',['-T','big'],big,b'',{'expect':'final','send':R(401,b'auth')}),
   ('timeout-short',['-T','big','--expect100-timeout','0.2'],big,b'',{'expect':'ignore','send':R()}),
   ('timeout-zero',['-T','big','--expect100-timeout','0'],big,b'',{'expect':'ignore','send':R()}),
   ('timeout-abc',['-T','up','--expect100-timeout','abc'],UP,b'',R()),
   ('disabled',['-T','big','-H','Expect:'],big,b'',R()),
   ('custom-small',['-T','up','-H','Expect: 100-continue'],UP,b'',{'expect':'ignore','send':R()}),
   ('field-position',['-T','big','-H','X-B: 1'],big,b'',{'expect':'continue','send':R()}),
   ('post-big',['--data-binary','@big'],big,b'',{'expect':'continue','send':R()}),
   ('d-big',['-d','@big'],big,b'',{'expect':'continue','send':R()}),
   ('threshold-at',['-T','b'],{'b':b'x'*1048576},b'',R()),('threshold-over',['-T','b'],{'b':BIG},b'',R()),
   ('stdin-ignore',['-T','-'],{},b'xyz',{'expect':'ignore','send':R()}),('stdin-continue',['-T','-'],{},b'xyz',{'expect':'continue','send':R()})]:
  rows.append(dict(name='expect-'+name,args=args,inputs=inputs,stdin=stdin,script=[step]))
 for name,args in [('T-I',['-T','up','-I']),('d-T',['-d','a','-T','up']),('T-missing',['-T','missing'])]:
  rows.append(dict(name='put-warn-'+name,prefix=WARN,args=args,inputs=UP,script=[]))
 return rows
