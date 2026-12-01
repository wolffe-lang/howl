#!/usr/bin/env python3
"""The default config file: $CURL_HOME/.curlrc, else $XDG_CONFIG_HOME/curlrc,
else $HOME/.curlrc, read before the command line unless -q or --disable comes
first. Every row is ported from a measurement of the pinned oracle, with the
three variables relative to the row's directory so printed paths are the same
on every host. Rows ending in -warn show warnings and notes. A line number after
comments or blank lines is a deliberate difference pinned in tools/policy-test."""

def R(status=200,body=b'OK'):
 return b'HTTP/1.1 %d Test\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%(status,len(body))+body

def HA(status=200,body=b'OK'):
 """The same fields for any method; no body after a HEAD request."""
 def step(method,target,fields):
  r=R(status,body);return r[:len(r)-len(body)] if method=='HEAD' and body else r
 return step

ALL={'CURL_HOME':'ch','XDG_CONFIG_HOME':'xdg','HOME':'hm'}
HOME_ONLY={**ALL,'CURL_HOME':None,'XDG_CONFIG_HOME':None}
H3={'ch/.curlrc':b'header = "X-Src: curl-home"\n','xdg/curlrc':b'header = "X-Src: xdg"\n','hm/.curlrc':b'header = "X-Src: home"\n'}
P=['-sS','--http1.1']
REL={'HOME':'home','CURL_HOME':None,'XDG_CONFIG_HOME':None}

def cases():
 rows=[]
 def row(name,args,prefix,inputs,env):rows.append(dict(name=name,args=args,prefix=prefix,inputs=inputs,env=env,urls=['{A}/x'],script=[HA(),HA()]))
 row('rc-order-all',[],P,H3,ALL)
 row('rc-order-xdg-home',[],P,{'ch':None,'xdg/curlrc':H3['xdg/curlrc'],'hm/.curlrc':H3['hm/.curlrc']},ALL)
 row('rc-order-home-only',[],P,{'ch':None,'xdg':None,'hm/.curlrc':H3['hm/.curlrc']},ALL)
 row('rc-order-curlhome-unset',[],P,H3,{**ALL,'CURL_HOME':None})
 row('rc-order-xdg-unset',[],P,H3,HOME_ONLY)
 row('rc-xdg-dotcurlrc',[],P,{'xdg/.curlrc':b'header = "X-Src: xdg-dot"\n','hm':None,'ch':None},ALL)
 row('rc-curlhome-nodot',[],P,{'ch/curlrc':b'header = "X-Src: ch-nodot"\n','hm':None,'xdg':None},ALL)
 row('rc-q-first',[],['-q','-sS','--http1.1'],H3,ALL)
 row('rc-q-second',[],['-sS','-q','--http1.1'],H3,ALL)
 row('rc-disable-first',[],['--disable','-sS','--http1.1'],H3,ALL)
 row('rc-K-and-curlrc',['-K','cfg'],P,{**H3,'cfg':b'header = "X-K: k"\n'},ALL)
 row('rc-curlrc-url',[],P,{'hm/.curlrc':b'url = "http://127.0.0.1:18780/fromrc"\n'},HOME_ONLY)
 row('rc-curlrc-silent',[],['--http1.1'],{'hm/.curlrc':b'silent\n'},HOME_ONLY)
 row('rc-curlrc-dir',[],P,{'hm/.curlrc/x':b''},HOME_ONLY)
 row('rc-curlrc-empty-home',[],P,{'hm/.curlrc':b'header = "X-Src: home"\n'},{**ALL,'CURL_HOME':'','XDG_CONFIG_HOME':''})
 row('rc-relative-unknown-warn',[],['--no-progress-meter','--http1.1'],{'home/.curlrc':b'nosuchoption = 1\n'},REL)
 row('rc-relative-header',[],P,{'home/.curlrc':b'header = "X-Src: rel"\n'},REL)
 row('rc-q-second-warn',[],['--no-progress-meter','-q','--http1.1'],{'home/.curlrc':b'header = "X-Src: rc"\n'},REL)
 row('rc-unquoted-trailing-warn',[],['--no-progress-meter','--http1.1'],{'home/.curlrc':b'user-agent = abc def\n'},REL)
 return rows
