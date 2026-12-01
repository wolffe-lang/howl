#!/usr/bin/env python3
"""Several URLs on one command line: output pairing, --remote-name-all, -f and
--fail-early, --retry per URL and %{urlnum}. Every row is ported from a
measurement of the pinned oracle; the two retry rows add --retry-delay 0.001,
which changes only the pause and the notice -s hides."""

def R(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

ONE,TWO='{A}/one.txt','{A}/two.txt'
BOTH=[R(body=b'1'),R(body=b'2')]
NP=['-q','--no-progress-meter','--http1.1']

def cases():
 rows=[]
 def row(name,args,urls,script,**kw):rows.append(dict(name=name,args=args,urls=urls,script=script,**kw))
 # --remote-name-all names every URL no output option pairs with.
 row('multi-rna-two',['--remote-name-all'],[ONE,TWO],BOTH)
 row('multi-rna-o-first',['--remote-name-all','-o','x'],[ONE,TWO],BOTH)
 row('multi-rna-no-remote-name',['--remote-name-all','--no-remote-name'],[ONE],[R(body=b'1')])
 row('multi-rna-o-dash',['--remote-name-all','-o','-'],[ONE,TWO],BOTH)
 row('multi-rna-w',['--remote-name-all','-w','%{filename_effective}\n'],[ONE,TWO],BOTH)
 row('multi-rna-no-rna',['--remote-name-all','--no-remote-name-all'],[ONE],[R(body=b'1')])
 row('multi-J-rna-two',['--remote-name-all','-J','-w','%{filename_effective}\n'],[ONE,TWO],[R(body=b'1',hdrs=[(b'Content-Disposition',b'attachment; filename="n1.txt"')]),R(body=b'2')])
 # -o and -O pair with URLs in order; an unpaired URL goes to stdout.
 row('multi-O-two-urls',['-O'],[ONE,TWO],BOTH)
 row('multi-remote-name-twice-two-urls',['-O','-O'],[ONE,TWO],BOTH)
 row('multi-o-o-two-urls',['-o','a','-o','b'],[ONE,TWO],BOTH)
 row('multi-o-one-two-urls',['-o','a'],[ONE,TWO],BOTH)
 row('multi-O-three-one-url',['-O','-O','-O'],[ONE],[R(body=b'1')])
 row('multi-O-many-warn',['-O','-O'],[ONE],[R(body=b'1')],prefix=NP)
 row('multi-O-after-url',[ONE,'-O'],[TWO],BOTH)
 row('multi-two-urls-stdout',[],[ONE,TWO],BOTH)
 row('multi-two-urls-w-urlnum',['-w','%{urlnum}\n'],[ONE,TWO],BOTH)
 # Under -f the exit status is the last transfer's; --fail-early stops at the first failure.
 row('multi-two-urls-fail-first',['-f'],[ONE,TWO],[R(404,b'nf'),R(body=b'2')])
 row('multi-two-urls-fail-early',['-f','--fail-early'],[ONE,TWO],[R(404,b'nf'),R(body=b'2')])
 row('multi-f-retry',['-f','--retry','1','--retry-delay','0.001'],[ONE,TWO],[R(503,b'bad'),R(503,b'bad'),R(body=b'2')])
 row('multi-fail-early-retry',['-f','--fail-early','--retry','1','--retry-delay','0.001'],[ONE,TWO],[R(503,b'bad'),R(503,b'bad'),R(body=b'2')])
 return rows
