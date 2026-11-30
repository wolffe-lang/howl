#!/usr/bin/env python3
"""-J/--remote-header-name with -O. Every row is ported from a measurement of the
pinned oracle. A retried -J whose first reply failed is a deliberate difference:
tools/policy-test pins the oracle's bytes beside howl's row."""

def R(status=200,body=b'J',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def HA(status=200,body=b'J',hdrs=(),reason=b'Test'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs,reason);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

def CD(value):return [(b'Content-Disposition',value)]
NAMED=CD(b'attachment; filename="named.txt"')
URLNAME=['{A}/path/url-name.txt']
CD_NAME=b'HTTP/1.1 200 OK\r\nContent-Disposition: attachment; filename="named.txt"\r\n'

def cases():
 rows=[]
 def row(name,args,script,urls=None,**kw):rows.append(dict(name=name,args=args,script=script,urls=urls or ['{A}/x'],**kw))
 # How a Content-Disposition value names the file; anything else falls back to the URL's name.
 for n,v in [('basic',b'attachment; filename="named.txt"'),('unquoted',b'attachment; filename=plain.txt'),
             ('path',b'attachment; filename="../up/x.txt"'),('abs',b'attachment; filename="/etc/abs.txt"'),
             ('backslash',b'attachment; filename="a\\b.txt"'),('empty',b'attachment; filename=""'),
             ('star',b"attachment; filename*=UTF-8''a%20b.txt"),('star-both',b"attachment; filename*=UTF-8''s.txt; filename=\"both.txt\""),
             ('inline',b'inline; filename="i.txt"'),('semicolon',b'attachment; filename="a;b.txt"'),('params',b'attachment; filename=p.txt; size=3'),
             ('case',b'ATTACHMENT; FILENAME="u.txt"'),('percent',b'attachment; filename="a%20b.txt"'),('escaped-quote',b'attachment; filename="a\\"b.txt"'),
             ('bare',b'filename="bare.txt"'),('spaces',b'attachment;   filename =  "sp.txt"'),('trailing-slash',b'attachment; filename="dir/"'),
             ('dot',b'attachment; filename="."'),('dotdot',b'attachment; filename=".."'),('utf8',b'attachment; filename="\xc3\xa9.txt"'),
             ('tab',b'attachment; filename="t\tb.txt"'),('unquoted-space',b'attachment; filename=a b.txt'),
             ('no-value',b'attachment; filename='),('first-of-two',b'attachment; filename="one.txt"; filename="two.txt"'),
             ('unterminated',b'attachment; filename="open.txt'),('nameish',b'attachment; xfilename="no.txt"')]:
  row('J-'+n,['-OJ','-w','%{filename_effective}'],[R(hdrs=CD(v))],URLNAME)
 row('J-none',['-OJ','-w','%{filename_effective}'],[R()],URLNAME)
 # A name that exists already is refused at the field, before any body.
 row('J-exists',['-OJ'],[R(body=b'new',hdrs=NAMED)],URLNAME,inputs={'named.txt':b'old'})
 row('J-exists-urlname',['-OJ'],[R(body=b'new')],URLNAME,inputs={'url-name.txt':b'old'})
 row('J-exists-warn',['-OJ'],[R(body=b'new',hdrs=NAMED)],prefix=['-q','--no-progress-meter','--http1.1'],inputs={'named.txt':b'old'})
 row('J-exists-chunked',['-OJ'],[CD_NAME+b'Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n3\r\nnew\r\n0\r\n\r\n'],inputs={'named.txt':b'old'})
 row('J-exists-empty',['-OJ'],[R(body=b'',hdrs=NAMED)],inputs={'named.txt':b'old'})
 row('J-exists-cd-late',['-OJ'],[b'HTTP/1.1 200 OK\r\nContent-Length: 3\r\nContent-Disposition: attachment; filename="named.txt"\r\nX-Pad: '+b'p'*20+b'\r\nConnection: close\r\n\r\nnew'],inputs={'named.txt':b'old'})
 # Which outputs -J applies to, and the header block.
 row('J-without-O',['-J'],[R(hdrs=NAMED)])
 row('J-with-i',['-OJ','-i'],[R(hdrs=NAMED)])
 row('J-with-o',['-J','-o','given'],[R(hdrs=NAMED)])
 row('J-head',['-OJ','-I'],[HA(hdrs=NAMED)])
 row('J-long',['--remote-name','--remote-header-name'],[R(hdrs=NAMED)])
 row('J-two-headers',['-OJ'],[R(hdrs=CD(b'attachment; filename="h1.txt"')+CD(b'attachment; filename="h2.txt"'))])
 row('J-chunked',['-OJ'],[b'HTTP/1.1 200 OK\r\nContent-Disposition: attachment; filename="chunked.txt"\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n1\r\nJ\r\n0\r\n\r\n'])
 row('J-empty-reply',['-OJ'],[{'ops':[]}])
 # A failed reply's header is ignored; a followed redirect's counts, else the last URL names the file.
 row('J-404',['-OJ'],[R(404,b'nf',NAMED)])
 row('J-404-f',['-OJ','-f'],[R(404,b'nf',NAMED)])
 row('J-redirect-fallback',['-OJ','-L','-w','%{filename_effective}'],[HA(302,b'',[(b'Location',b'/final/second.txt')],b'Moved'),R()],['{A}/start/first.txt'])
 row('J-redirect-cd-on-302',['-OJ','-L','-w','%{filename_effective}'],[HA(302,b'',[(b'Location',b'/final/second.txt')]+CD(b'attachment; filename="r.txt"'),b'Moved'),R()],['{A}/start/first.txt'])
 row('J-C',['-OJ','-C','-','-w','%{filename_effective}'],[R()],URLNAME,inputs={'url-name.txt':b'abc'})
 return rows
