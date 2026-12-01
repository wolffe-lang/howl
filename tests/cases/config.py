#!/usr/bin/env python3
"""-K/--config files: line syntax, quoting, warnings, errors, nesting, stdin,
`url`, `next` and options set from a file. Every row is ported from a
measurement of the pinned oracle except cfg-argv-no-include, first measured by
this family's capture. Rows ending in -warn run with progress output off and
errors shown. An indented comment and the line numbers after comments or blank
lines are deliberate differences pinned in tools/policy-test."""

def R(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def HA(status=200,body=b'OK',hdrs=(),reason=b'Test'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body,hdrs,reason);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

def RD(code,loc):return HA(code,b'',[(b'Location',loc)],b'Moved')

A=b'http://127.0.0.1:18780'
NP=['-q','--no-progress-meter','--http1.1']
INNER=b'header = "X-Inner: 1"\n'

def cases():
 rows=[]
 def row(name,args,script,urls=None,**kw):rows.append(dict(name=name,args=args,script=script,urls=['{A}/x'] if urls is None else urls,**kw))
 for n,c in [('eq',b'header = "X-A: 1"\n'),('colon',b'header: "X-A: 1"\n'),('space',b'header "X-A: 1"\n'),
             ('dashdash',b'--header "X-A: 1"\n'),('dash-short',b'-H "X-A: 1"\n'),('dashdash-eq',b'--header = "X-A: 1"\n'),
             ('unquoted-spaces',b'header = X-A: 1 2\n'),('unquoted-ua',b'user-agent = abc def\n'),
             ('escapes',b'header = "X-E: a\\tb\\"c\\\\d"\n'),('escape-n',b'header = "X-E: a\\nb"\n'),('escape-r-v',b'user-agent = "a\\rb\\vc"\n'),
             ('escape-unknown',b'header = "X-E: a\\qb"\n'),('comment',b'# comment\nheader = "X-A: 1"\n'),
             ('blank-lines',b'\n\n  \nheader = "X-A: 1"\n\n'),
             ('crlf',b'header = "X-A: 1"\r\nuser-agent = "crlf"\r\n'),('url',b'url = "'+A+b'/fromcfg"\n'),
             ('two-urls',b'url = "'+A+b'/one"\nurl = "'+A+b'/two"\n'),
             ('bare-flag',b'include\n'),('bare-short',b'-i\n'),('unknown',b'foo = bar\n'),('missing-param',b'header\n'),
             ('nested',b'config = "inner"\n'),('trailing-comment',b'header = "X-A: 1" # trailing\n'),('unterminated',b'header = "X-A: 1\n'),
             ('no-newline-eof',b'header = "X-A: 1"'),('value-eq',b'user-agent = "=x"\n'),('value-unquoted-eq',b'user-agent = =x\n'),
             ('value-unquoted-colon',b'user-agent = :x\n'),('tab-sep',b'user-agent\t"tab"\n'),('multi-header',b'header = "X-A: 1"\nheader = "X-B: 2"\n'),
             ('bundle',b'-sSi\n'),('no-dash-short',b'H "X-A: 1"\n'),('empty-file',b''),('bom',b'\xef\xbb\xbfheader = "X-A: 1"\n'),
             ('quoted-option',b'"header" = "X-A: 1"\n'),('upper-option',b'HEADER = "X-A: 1"\n'),('eq-nospace',b'header="X-A: 1"\n'),
             ('colon-nospace',b'user-agent:abc\n'),('dash-eq-short',b'-A = x\n'),('no-prefix-negated',b'no-include\n'),
             ('url-unquoted',b'url = '+A+b'/unq\n'),('output',b'output = "f"\n'),('next',b'url = "'+A+b'/one"\nnext\nurl = "'+A+b'/two"\n'),
             ('leading-ws-option',b'   user-agent = "ws"\n'),('quote-mid',b'user-agent = ab"cd"\n'),('backslash-unquoted',b'user-agent = a\\tb\n'),
             ('empty-quoted',b'user-agent = ""\n'),('long-line',b'user-agent = "'+b'a'*70000+b'"\n')]:
  urls=[] if n in ('url','two-urls','url-unquoted','next') else None
  row('cfg-'+n,['-K','cfg'],[HA(),HA()],urls,inputs={'cfg':c,'inner':INNER})
 row('cfg-missing',['-K','absent'],[HA()])
 row('cfg-stdin',['-K','-'],[HA()],stdin=b'header = "X-A: stdin"\n')
 row('cfg-dir',['-K','adir'],[HA()],inputs={'adir':None})
 row('cfg-two',['-K','c1','-K','c2'],[HA()],inputs={'c1':b'header = "X-1: 1"\n','c2':b'header = "X-2: 2"\n'})
 row('cfg-cmdline-after',['-K','cfg','-A','cmd'],[HA()],inputs={'cfg':b'user-agent = "cfg"\n'})
 row('cfg-cmdline-before',['-A','cmd','-K','cfg'],[HA()],inputs={'cfg':b'user-agent = "cfg"\n'})
 row('cfg-long',['--config','cfg'],[HA()],inputs={'cfg':b'header = "X-A: 1"\n'})
 row('cfg-attached',['-Kcfg'],[HA()],inputs={'cfg':b'header = "X-A: 1"\n'})
 row('cfg-unknown-then-valid',['-K','cfg'],[HA()],inputs={'cfg':b'foo\nheader = "X-A: 1"\n'})
 row('cfg-q-inside',['-K','cfg'],[HA()],inputs={'cfg':b'-q\n'})
 # Errors and warnings shown.
 for n,c in [('line2-after-option',b'header = "X-A: 1"\nfoo\n'),('line3-options',b'header = "X-A: 1"\nheader = "X-B: 1"\nfoo\n'),
             ('unquoted-trailing',b'user-agent = abc def\n'),('unterminated',b'user-agent = "abc\n'),('missing-param-line2',b'header = "X-A: 1"\nheader\n')]:
  row('cfg-'+n+'-warn',['-K','cfg'],[HA()],prefix=NP,inputs={'cfg':c})
 # Option groups, long values and options set from a file.
 row('cfg-next-scope',['-K','cfg'],[HA(body=b'1'),HA(body=b'2')],[],inputs={'cfg':b'header = "X-A: 1"\nurl = "'+A+b'/one"\nnext\nheader = "X-B: 1"\nurl = "'+A+b'/two"\n'})
 row('cfg-next-cmdline',['-H','X-C: 1','-K','cfg'],[HA(body=b'1'),HA(body=b'2')],[],inputs={'cfg':b'url = "'+A+b'/one"\nnext\nurl = "'+A+b'/two"\n'})
 row('cfg-long-line-u',['-K','cfg'],[HA()],inputs={'cfg':b'user-agent = "'+b'u'*70000+b'"\n'})
 row('cfg-redirect-limit',['-K','cfg'],[RD(302,b'/a'),RD(302,b'/b'),HA(body=b'end')],inputs={'cfg':b'location\nmax-redirs = 1\n'})
 row('cfg-K-stdin-T-stdin',['-K','-','-T','-'],[HA()],stdin=b'header = "X-A: 1"\n')
 # A negation on the command line, as a file's no-include.
 row('cfg-argv-no-include',['-i','--no-include'],[HA()])
 return rows
