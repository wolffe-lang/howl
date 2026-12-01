#!/usr/bin/env python3
"""URL globbing: sets, ranges, order, escapes, errors, #N output names, globs in
-T names and in a config file's url line, and -g. Every row is ported from a
measurement of the pinned oracle, except globuse-host, first measured by this
family's capture (the fixture listens on 127.0.0.1 only, so its second host is
localhost); globuse-retry adds --retry-delay 0.001, which changes only the pause
and the notice -s hides. The 10^18-member glob is a row of tools/measure."""

def R(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def HA(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs,reason);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

A='{A}'
MANY=[HA()]*14
W=['-w','%{urlnum}:%{url}\n']
UP={'up1':b'1','up2':b'2'}

def cases():
 rows=[]
 def row(name,args,urls,script,**kw):rows.append(dict(name=name,args=args,urls=urls,script=script,**kw))
 for n,p in [('list','/{a,b}'),('range','/[1-3]'),('alpha','/[a-c]'),('pad','/[08-11]'),('step','/[1-10:4]'),
             ('alpha-step','/[a-g:3]'),('two','/{a,b}[1-2]'),('single','/{a}'),('empty-elem','/{a,}'),('empty-first','/{,a}'),
             ('empty-list','/{}'),('escape','/\\{a\\}'),('query','/x?{a,b}'),('upper','/[A-C]'),('mixed-case','/[a-C]'),
             ('pad-mismatch','/[1-010]'),('zero','/[0-2]'),('neg','/[-1-2]'),('same','/[2-2]'),('step-big','/[1-3:10]'),
             ('list-spaces','/{a, b}'),('pad-alpha','/[a-a]'),('escape-bracket','/\\[1-2\\]'),('percent','/%7Ba,b%7D'),
             ('brace-comma-escape','/{a\\,b,c}'),('three','/{a,b}{c,d}[1-2]'),('named','/{<n>a,b}'),('fragment','/x#{a,b}')]:
  row('glob-'+n,W,[A+p],MANY)
 for n,p in [('reverse','/[3-1]'),('unclosed-brace','/{a,b'),('unclosed-bracket','/[1-'),('alpha-num','/[a-1]'),('step0','/[1-3:0]'),
             ('stepneg','/[1-3:-1]'),('nested','/{a,{b,c}}'),('lone-close-bracket','/a]'),('lone-close-brace','/a}'),
             ('bracket-text','/[abc]'),('brace-in-bracket','/[{]'),('empty-bracket','/[]'),
             ('bracket-in-brace','/{a,[1-2]}'),('long-number','/[1-99999999999999999999]'),('named-twice','/{<n>a,b}{<n>c,d}'),
             ('trailing-dash','/[1-]'),('host','http://{a,b'),('position-late','/aaaaaaaaaa/bbbbbbbbbb/[2-1]')]:
  row('globerr-'+n,[],[A+p if p.startswith('/') else p],[])
 for n,a,urls,s in [('o-hash',['-o','out-#1-#2'],[A+'/{a,b}[1-2]'],MANY),('o-hash-missing',['-o','out-#3'],[A+'/{a,b}'],MANY),
                    ('o-hash-zero',['-o','out-#0'],[A+'/{a,b}'],MANY),('o-hash-double',['-o','out-##1'],[A+'/{a,b}'],MANY),
                    ('o-single',['-o','same'],[A+'/{a,b}'],[R(body=b'1'),R(body=b'2')]),('O',['-O'],[A+'/f[1-2].txt'],MANY),
                    ('named-o',['-o','f-#<n>'],[A+'/{<n>a,b}'],MANY),('host',[],['http://{127.0.0.1,localhost}:18780/h'],MANY),
                    ('port',[],['http://127.0.0.1:{18780,18781}/p'],MANY),('f',['-f'],[A+'/{a,b}'],[R(404,b'nf'),R(body=b'2')]),
                    ('fail-early',['-f','--fail-early'],[A+'/{a,b}'],[R(404,b'nf'),R(body=b'2')]),
                    ('globoff',['-g'],[A+'/{a,b}[1-3]'],MANY),('globoff-long',['--globoff'],[A+'/{a,b}'],MANY),
                    ('two-urls',['-w','%{urlnum} '],[A+'/{a,b}',A+'/[1-2]'],MANY),('o-hash-text',['-o','#1.txt'],[A+'/{a,b}'],MANY),
                    ('rna',['--remote-name-all'],[A+'/{a,b}.txt'],MANY),('O-then-stdout',['-O'],[A+'/{a,b}.txt',A+'/c'],MANY),
                    ('globoff-error',['-g'],[A+'/[3-1]'],MANY),('o-hash-in-dir',['--create-dirs','-o','d#1/f'],[A+'/{a,b}'],MANY),
                    ('w-urlnum-filename',['-o','o#1','-w','%{urlnum} %{filename_effective}\n'],[A+'/{a,b}'],MANY),
                    ('retry',['--retry','1','--retry-delay','0.001'],[A+'/{a,b}'],[R(503,b'bad'),R(body=b'1'),R(body=b'2')]),
                    ('redirect',['-L'],[A+'/{a,b}'],[HA(302,b'',[(b'Location',b'/end')],b'Moved'),HA(body=b'1'),HA(body=b'2')]),
                    ('T-glob-url',['-T','up'],[A+'/{a,b}'],MANY)]:
  row('globuse-'+n,a,urls,s,inputs={'up':b'xyz'})
 # Globs in -T names: each member is a transfer, the upload varying slowest.
 row('glob-T-brace-dir',['-T','up{1,2}'],[A+'/dir/'],[R(),R()],inputs=UP)
 row('glob-T-bracket-noslash',['-T','up[1-2]'],[A+'/x'],[R(),R()],inputs=UP)
 row('glob-T-and-url-glob',['-T','up{1,2}'],[A+'/{a,b}/'],[R()]*4,inputs=UP)
 row('glob-T-urlnum',['-T','up{1,2}','-w','%{urlnum}\n'],[A+'/dir/'],[R(),R()],inputs=UP)
 row('glob-T-missing',['-T','up{1,3}'],[A+'/dir/'],[R(),R()],inputs=UP)
 row('glob-T-error',['-T','up{1,2'],[A+'/x'],[R(),R()],inputs=UP)
 # A glob in a config file's url line.
 row('glob-cfg-url',['-K','cfg',*W],[],[HA(),HA()],inputs={'cfg':b'url = "http://127.0.0.1:18780/{a,b}"\n'})
 return rows
