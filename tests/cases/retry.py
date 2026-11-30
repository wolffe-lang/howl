#!/usr/bin/env python3
"""--retry, --retry-delay, --retry-max-time, --retry-all-errors and
--retry-connrefused. Only the decisive sleeping rows are kept; every other
schedule is a unit test of the scheduling function at a fixed clock. A row's
`gaps` lists the nominal seconds between its requests, which
tools/retry-timing checks against a band; the byte comparison ignores it."""

def R(status=200,body=b'good',hdrs=()):
 h=b'HTTP/1.1 %d Test\r\n'%status
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def HA(status=200,body=b'good',hdrs=()):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

def bad(code,hdrs=(),body=b'bad'):return R(code,body,hdrs)

EMPTY={'ops':[]}
TRUNC=b'HTTP/1.1 200 OK\r\nContent-Length: 10\r\nConnection: close\r\n\r\nabc'
BADCHUNK=b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\nzz\r\nOK\r\n0\r\n\r\n'
NP=['-q','--no-progress-meter','--http1.1']

def cases():
 rows=[]
 def row(name,args,script,**kw):rows.append(dict(name=name,args=args,script=script,**kw))
 # Which statuses are transient: eight retried (one second each), eleven not.
 for code in (408,429,500,502,503,504,522,524,400,404,501,505,521,523,525,421,599,310,200):
  row(f'retry-status-{code}',['--retry','1','-w','\n%{num_retries}'],[bad(code),R()])
 # Neither modifier, nor a delay or a budget alone, retries anything.
 row('retry-delay-only',['--retry-delay','1'],[bad(503),R()])
 row('retry-maxtime-only',['--retry-max-time','5'],[bad(503),R()])
 row('retry-all-no-retry',['--retry-all-errors'],[bad(503),R()])
 row('retry-connrefused-only',['--retry-connrefused'],[],urls=['{R}/x'])
 row('retry-after-404',['--retry','1'],[bad(404,[(b'Retry-After',b'1')]),R()])
 # Failures that are not transient end at once without --retry-all-errors.
 for n,step in [('empty',EMPTY),('truncated',TRUNC),('badchunk',BADCHUNK)]:
  row('retry-'+n,['--retry','1'],[step,R()])
 row('retry-refused',['--retry','1'],[],urls=['{R}/x'])
 row('retry-404-all',['--retry','1','--retry-all-errors'],[bad(404),R()])
 row('retry-404-f',['--retry','1','-f'],[bad(404),R()])
 # Parsing.
 for n,v in [('neg','-1'),('abc','abc'),('decimal','1.5'),('empty',''),('suffix','1x'),('huge','99999999999'),('plus','+1')]:
  row('retry-parse-'+n,['--retry',v],[R()])
 for n,a in [('delay-neg',['--retry-delay','-1']),('delay-abc',['--retry-delay','abc']),('maxtime-abc',['--retry-max-time','abc']),
             ('maxtime-neg',['--retry-max-time','-1']),('delay-huge',['--retry-delay','99999999999'])]:
  row('retry-parse-'+n,['--retry','1',*a],[R()])
 row('retry-parse-missing',['--retry'],[],urls=[])
 # A Retry-After that would end at or past --retry-max-time stops at once.
 row('retry-ra-huge-maxtime',['--retry','1','--retry-max-time','2'],[bad(503,[(b'Retry-After',b'100')]),R()])
 row('retry-ra2-maxtime2',['--retry','1','--retry-max-time','2'],[bad(503,[(b'Retry-After',b'2')]),R()])
 row('retry-warn-ra-maxtime',['--retry','1','--retry-max-time','2'],[bad(503,[(b'Retry-After',b'3')]),R()],prefix=NP)
 # Sleeping rows: about thirty seconds per binary.
 row('retry-warn-503',['--retry','2'],[bad(503),bad(503),R()],prefix=NP,gaps=[1,2])
 row('retry-warn-f',['--retry','1','-f'],[bad(503),bad(503)],prefix=NP,gaps=[1])
 row('retry-warn-refused',['--retry','1','--retry-connrefused'],[],prefix=NP,urls=['{R}/x'])
 row('retry-warn-empty-all',['--retry','1','--retry-all-errors'],[EMPTY,R()],prefix=NP,gaps=[1])
 row('retry-warn-truncated-all',['--retry','1','--retry-all-errors'],[TRUNC,R()],prefix=NP,gaps=[1])
 row('retry-warn-404-all-f',['--retry','1','--retry-all-errors','-f'],[bad(404),R()],prefix=NP,gaps=[1])
 row('retry-warn-delay-half',['--retry','1','--retry-delay','0.5'],[bad(503),R()],prefix=NP,gaps=[0.5])
 row('retry-warn-retry-after',['--retry','1'],[bad(503,[(b'Retry-After',b'2')]),R()],prefix=NP,gaps=[2])
 row('retry-backoff-maxtime',['--retry','3','--retry-max-time','0.5'],[bad(503)]*4,gaps=[1])
 row('retry-w-exhaust',['--retry','1','-w','\n%{num_retries} %{http_code}'],[bad(503),bad(503)])
 row('retry-o-existing',['--retry','1','-o','out'],[bad(503),R()],inputs={'out':b'previous-content'})
 row('retry-D',['--retry','1','-D','hdrs','-o','out'],[bad(503),R()])
 row('retry-i',['--retry','1','-i'],[bad(503),R()])
 row('retry-post',['--retry','1','-d','a=b'],[bad(503),R()])
 row('retry-put-file',['--retry','1','-T','up'],[bad(503),R()],inputs={'up':b'xyz'})
 row('retry-post-stdin',['--retry','1','--data-binary','@-'],[bad(503),R()],stdin=b'abc')
 row('retry-after-redirect',['-L','--retry','1','-w','\n%{num_retries} %{num_redirects} %{url_effective}'],
     [HA(302,b'',[(b'Location',b'/end')]),bad(503),HA(302,b'',[(b'Location',b'/end')]),HA()],urls=['{A}/start'])
 row('retry-two-urls',['--retry','1'],[bad(503),R(body=b'1'),bad(503),R(body=b'2')],urls=['{A}/one','{A}/two'])
 return rows
