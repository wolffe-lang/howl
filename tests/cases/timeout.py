"""Measured timeout rows; duration fields alone have explicit comparison bands."""
A='{A}';B='{B}';H='{H}';REFUSED='{R}'
NP=['-q','--no-progress-meter','--http1.1']
QUIET=['-q','-s','--http1.1']
HOLD={'ops':[('hold',)]}
NOREAD={'nobody':True,'ops':[('hold-noread',)]}
PART=b'HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nabc'
HP=b'HTTP/1.1 200 OK\r\nX-A: 1\r\n'
OPTIONS=['max-time','connect-timeout','retry-delay','retry-max-time','expect100-timeout']
DOTS=[('one','1.'),('zero','0.'),('suffix','1.s'),('double','1..5'),('comma','1.,5'),('ten','10.'),('zeros','00.')]

def R(status=200,body=b'OK',headers=(),reason='Test'):
 return ('HTTP/1.1 %d %s\r\n'%(status,reason)).encode()+b''.join((k+': '+v+'\r\n').encode() for k,v in headers)+('Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)).encode()+body

def RD(target='/end'):
 return R(302,b'', [('Location',target)],reason='Moved')

def late(seconds=1.2):return {'ops':[('sleep',seconds),('send',R())]}
def partial(data=PART):return {'ops':[('send',data),('hold',)]}
def case(name,args,script=None,**kw):
 return dict(name=name,args=args,urls=['{A}/x'],script=[R()] if script is None else script,**kw)

def cases():
 rows=[]
 def row(name,args,script=None,**kw):
  urls=kw.pop('urls',['{A}/x']);r=case(name,args,script,**kw);r['urls']=urls;rows.append(r)
 row('maxtime-hold',['-m','1'],[HOLD],limits=[1000])
 row('maxtime-partial',['-m','1'],[partial()],limits=[1000])
 row('maxtime-chunked-partial',['-m','1'],[partial(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n')],limits=[1000])
 row('maxtime-close-partial',['-m','1'],[partial(b'HTTP/1.1 200 OK\r\n\r\nabc')],limits=[1000])
 row('maxtime-header-partial',['-m','1'],[partial(HP)],limits=[1000])
 row('maxtime-half',['-m','0.5'],[HOLD],limits=[500])
 row('maxtime-zero',['-m','0'],[late()])
 row('maxtime-ok',['-m','5'])
 # Send the exact ten-byte prefix early, then leave a guard across the
 # one-second end. Later drips still expose a disabled/extended deadline.
 row('maxtime-drip',['-m','1'],[{'ops':[('send',b'HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n'),('send',b'xxxx'),('sleep',.1),('send',b'xxx'),('sleep',.1),('send',b'xxx'),('sleep',1.3),('drip',b'x',.1,30),('hold',)]}],limits=[1000])
 row('maxtime-retry',['-m','0.5','--retry','1'],[HOLD,HOLD],limits=[500,500])
 row('maxtime-redirect',['-m','1','-L'],[RD(),HOLD],urls=['{A}/start'],limits=[1000])
 row('maxtime-upload',['-m','1','-T','big8','-H','Expect:'],[NOREAD],inputs={'big8':b'u'*(8<<20)},limits=[1000])
 row('maxtime-i',['-m','1','-i'],[partial()],limits=[1000])
 row('maxtime-w',['-m','0.5','-w','\n%{http_code} %{size_download}'],[partial()],limits=[500])
 row('maxtime-long',['--max-time','0.5'],[HOLD],limits=[500])
 row('maxtime-silent',['-m','0.5'],[HOLD],prefix=QUIET,limits=[])
 for name,value in [('dot1','.1'),('abc','abc'),('neg','-1'),('exp','1e1'),('empty',''),('two-dots','1.5.5'),('hex','0x10'),('comma','1,5'),('space',' 1'),('inf','inf'),('nan','nan'),('big','2147483648'),('huge','99999999999999999999'),('plus','+1'),('many-decimals','0.0000001'),('suffix','1s')]:
  row('maxtime-parse-'+name,['-m',value])
 for name,args,limit in [('held',['--connect-timeout','1'],1000),('held-half',['--connect-timeout','0.5'],500),('held-m',['-m','1'],1000),('held-both-m-first',['--connect-timeout','2','-m','1'],1000),('held-both-ct-first',['--connect-timeout','1','-m','2'],1000)]:
  row('connect-'+name,args,[],urls=['{H}/x'],held=True,limits=[limit])
 row('connect-ok-then-hold',['--connect-timeout','1','-m','2'],[HOLD],limits=[2000])
 row('connect-refused',['--connect-timeout','1'],[],urls=['{R}/x'],refusal=True)
 row('connect-retry',['--connect-timeout','0.5','--retry','1'],[],urls=['{H}/x'],held=True,limits=[500,500])
 row('connect-held-w',['--connect-timeout','0.5','-w','\n%{http_code} %{num_connects}'],[],urls=['{H}/x'],held=True,limits=[500])
 row('connect-held-silent',['--connect-timeout','0.5'],[],prefix=QUIET,urls=['{H}/x'],held=True,limits=[])
 for name,value in [('dot5','.5'),('abc','abc'),('neg','-1'),('zero','0'),('empty','')]:row('connect-parse-'+name,['--connect-timeout',value])
 # Follow-up values show the ignored suffix's meaning, not only acceptance.
 for value in ['1e1','0x10','1,5','1.5.5','1s','2.0']:
  row('fu-m-value-'+('2.' if value=='2.0' else value),['-m',value],[late()] if value=='0x10' else [HOLD],**({} if value=='0x10' else {'limits':[1500 if value=='1.5.5' else 2000 if value=='2.0' else 1000]}))
 row('fu-ct-value-1x',['--connect-timeout','1x'],[],urls=['{H}/x'],held=True,limits=[1000])
 row('retry-timeout',['--retry','1','-m','0.5'],[HOLD,R(body=b'good')],limits=[500])
 row('retry-warn-timeout',['--retry','1','-m','0.5'],[HOLD,R(body=b'good')],prefix=NP,limits=[500])
 row('fu-cl-mismatch',['-d','abc','-H','Content-Length: 5','-m','2'],[HOLD],limits=[2000])
 # The contract's 57 ordinary rows precede these gap witnesses.
 assert len(rows)==57,len(rows)
 for opt in OPTIONS:
  for name,value in [('suffix','1s'),('hex','0x10'),('bound','9223372036854774'),('bound-frac','9223372036854774.999999'),('overflow','9223372036854775')]:
   row('duration-'+opt+'-'+name,['--'+opt,value])
 for name,value in [('zeros','00'),('zero-point-zero','0.0'),('one-point-zero','1.0'),('sub-ms','0.0001')]:
  row('timeout-number-'+name,['-m',value],[late()] if name=='sub-ms' else None)
 row('timeout-two-urls',['-m','0.5'],[HOLD,HOLD],urls=['{A}/x','{A}/y'],limits=[500,500])
 row('timeout-connect-redirect-held',['-L','--connect-timeout','0.5'],[RD('http://127.0.0.1:18783/x')],urls=['{A}/start'],held=True,limits=[500])
 row('timeout-max-redirect-held',['-L','-m','1'],[{'ops':[('sleep',.3),('send',RD('http://127.0.0.1:18783/x'))]}],urls=['{A}/start'],held=True,limits=[1000])
 row('timeout-header-partial-i',['-m','0.5','-i'],[partial(HP)],limits=[500])
 row('timeout-header-partial-w',['-m','0.5','-w','\n%{http_code}'],[partial(HP)],limits=[500])
 row('timeout-expect-cut',['-m','0.5','-T','big2'],[NOREAD],inputs={'big2':b'u'*(2<<20)},limits=[500])
 row('timeout-output-partial',['-m','0.5','-o','out'],[partial()],limits=[500])
 row('timeout-stall-data',['-m','0.5','-d','@big8','-H','Expect:'],[NOREAD],inputs={'big8':b'u'*(8<<20)},limits=[500])
 row('timeout-stall-stdin',['-m','0.5','-T','-','-H','Expect:'],[NOREAD],stdin=b'u'*(8<<20),limits=[500])
 row('timeout-redirect-then-hold',['-L','-m','1'],[{'ops':[('sleep',.3),('send',RD())]},HOLD],urls=['{A}/start'],limits=[1000])
 row('timeout-redirect-split',['-L','-m','1'],[{'ops':[('sleep',.6),('send',RD())]},late(.6)],urls=['{A}/start'],limits=[1000])
 row('timeout-redirect-split-w',['-L','-m','1','-w','\n%{num_redirects}'],[{'ops':[('sleep',.6),('send',RD())]},late(.6)],urls=['{A}/start'],limits=[1000])
 row('timeout-config-max',['-K','cfg'],[HOLD],inputs={'cfg':b'max-time = 0.1\n'},limits=[100])
 row('timeout-last-value',['-m0.1','--max-time','0'],[late(.2)])
 row('timeout-next-budget',['-m','0.1','{A}/first','--next','-q','-sS','--http1.1','-m','0'],[HOLD,late(.2)],urls=['{A}/second'],limits=[100])
 kept={'send':R().replace(b'Connection: close\r\n',b''),'keep':True}
 row('timeout-reuse-clears-budget',['-m','0.2','{A}/first','--next','-q','-sS','--http1.1'],[kept,late(.3)],urls=['{A}/second'])
 row('timeout-reuse-new-budget',['-m','0.5','{A}/first','--next','-q','-sS','--http1.1','-m','0.1'],[kept,HOLD],urls=['{A}/second'],limits=[100])
 return rows

def dot_policies():
 """Separate oracle refusals and howl acceptance; no ordinary capture is changed."""
 return [(opt,name,value,case('duration-dot-'+opt+'-'+name,['--'+opt,value])) for opt in OPTIONS for name,value in DOTS]

def dot_semantics():
 return [case('howl-maxtime-trailing-dot',['-m','1.'],[HOLD],limits=[1000]),
         case('howl-maxtime-frac-only',['-m','0.'],[late()]),
         dict(case('howl-connect-trailing-dot',['--connect-timeout','1.'],[],held=True,limits=[1000]),urls=['{H}/x']),
         case('howl-connect-zero-dot',['--connect-timeout','0.'],[late()])]
