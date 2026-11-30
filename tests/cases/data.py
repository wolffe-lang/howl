#!/usr/bin/env python3
"""-d, --data-ascii, --data-binary, --data-raw, --data-urlencode and -G."""

def R(status=200,body=b'OK',close=True):
 return b'HTTP/1.1 %d Test\r\nContent-Length: %d\r\n%s\r\n'%(status,len(body),b'Connection: close\r\n' if close else b'')+body

def HA():
 def step(method,target,fields):
  r=R();return r[:-2] if method=='HEAD' else r
 return step

DATA=b'a\r\nb\x00c\n'
WARN=['-q','--no-progress-meter','--http1.1']

def cases():
 rows=[]
 for name,args,inputs,stdin in [
   ('basic',['-d','a=b'],{},b''),('two',['-d','a=b','-d','c=d'],{},b''),('empty',['-d',''],{},b''),
   ('file',['-d','@data'],{'data':DATA},b''),('file-missing',['-d','@missing'],{},b''),('stdin',['-d','@-'],{},b'x\r\ny\n'),
   ('raw-at',['--data-raw','@data'],{'data':DATA},b''),('ascii',['--data-ascii','a=b'],{},b''),
   ('binary-file',['--data-binary','@data'],{'data':DATA},b''),('binary-two',['--data-binary','a','--data-binary','b'],{},b''),
   ('binary-stdin',['--data-binary','@-'],{},b'x\r\ny\n'),('mixed',['-d','a','--data-binary','b','--data-raw','c','--data-urlencode','d e'],{},b''),
   ('ct-override',['-d','a','-H','Content-Type: text/plain'],{},b''),('ct-remove',['-d','a','-H','Content-Type:'],{},b''),
   ('head-conflict',['-d','a','-I'],{},b''),('w-size-upload',['-d','abc','-w','\n%{size_upload} %{method}'],{},b''),
   ('at-in-name',['-d','@da@ta'],{'da@ta':b'q'},b''),('at-only',['-d','@'],{},b''),('file-binary-nul',['--data-binary','@nul'],{'nul':b'\x00\x01\xff'},b''),
   ('file-dir',['-d','@adir'],{'adir':None},b''),('long',['--data','a=b'],{},b''),('attached',['-da=b'],{},b''),
   ('header-cl',['-d','abc','-H','Content-Length: 3'],{},b''),('field-order',['-d','a','-H','X-A: 1','-A','ua'],{},b''),
   ('cl-position',['-d','abc','-H','X-B: 1','-H','Content-Length: 3','-H','X-C: 1'],{},b''),
   ('ct-position',['-d','abc','-H','X-B: 1','-H','Content-Type: t/t','-H','X-C: 1'],{},b''),
   ('G-after',['-d','a=b','-G'],{},b''),('X-PUT',['-X','PUT','-d','a=b'],{},b''),('X-GET',['-X','GET','-d','a=b'],{},b''),
   ('X-DELETE',['-X','DELETE','-d','a=b'],{},b''),('w-method',['-d','a','-w','\n%{method}'],{},b'')]:
  rows.append(dict(name='data-'+name,args=args,inputs=inputs,stdin=stdin,script=[HA()]))
 for name,value in [('plain','hello world'),('eq','=a&b=c'),('name','name=a b&c'),('file','@uf'),('name-file','n@uf'),
   ('name-space','na me=x y'),('specials',"k=~!*()'.-_ %+/:;=?@[]#$,"),('utf8','k=é'),('empty-value','k='),('empty',''),
   ('eq-only','='),('stdin','@-'),('name-stdin','n@-'),('at-only','@'),('newline','k=a\nb'),('percent','k=%41'),
   ('ctrl','k=\x01\x7f'),('file-missing','@missing'),('two-eq','a=b=c')]:
  rows.append(dict(name='urlenc-'+name,args=['--data-urlencode',value],inputs={'uf':b'x y\n&'},stdin=b'in put\n',script=[HA()]))
 for name,args,path in [('basic',['-G','-d','a=b'],'/x'),('two',['-G','-d','a','-d','b'],'/x'),('query',['-G','-d','a=b'],'/x?q=1'),
   ('urlenc',['-G','--data-urlencode','a b'],'/x'),('head',['-G','-I','-d','a=b'],'/x'),('nodata',['-G'],'/x'),
   ('fragment',['-G','-d','a=b'],'/x#frag'),('binary',['-G','--data-binary','@data'],'/x'),('X-post',['-G','-X','POST','-d','a=b'],'/x'),
   ('empty',['-G','-d',''],'/x'),('query-empty',['-G','-d','a'],'/x?'),('raw-amp',['-G','--data-raw','a&b c'],'/x'),
   ('noslash',['-G','-d','a=b'],''),('long',['--get','-d','a=b'],'/x'),('w',['-G','-d','a=b','-w','\n%{url} %{method} %{size_upload}'],'/x')]:
  rows.append(dict(name='get-'+name,args=args,urls=['{A}'+path],inputs={'data':DATA},script=[HA()]))
 for name,args in [('d-I',['-d','a','-I']),('I-d',['-I','-d','a']),('d-missing',['-d','@missing'])]:
  rows.append(dict(name='data-warn-'+name,prefix=WARN,args=args,script=[]))
 return rows
