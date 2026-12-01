#!/usr/bin/env python3
"""--next and -: on the command line: each group has its own local options and
URLs, while --fail-early and -s reach every group; the exit status is the last
transfer's and %{urlnum} counts URLs across the whole line. Every row is ported
from a measurement of the pinned oracle; each later group repeats -sS."""

def R(status=200,body=b'OK'):
 return b'HTTP/1.1 %d Test\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%(status,len(body))+body

ONE,TWO,THREE='{A}/one.txt','{A}/two.txt','{A}/three.txt'
B2=[R(body=b'1'),R(body=b'2')]
NX=['--next','-sS']

def cases():
 rows=[]
 def row(name,args,urls,script,**kw):rows.append(dict(name=name,args=args,urls=urls,script=script,**kw))
 row('next-header',['-H','X-A: 1',ONE,*NX],[TWO],B2)
 row('next-colon',['-H','X-A: 1',ONE,'-:','-sS'],[TWO],B2)
 row('next-output',['-o','a',ONE,*NX,'-o','b'],[TWO],B2)
 row('next-two-in-first',['-o','a',ONE,THREE,*NX],[TWO],[R(body=b'1'),R(body=b'3'),R(body=b'2')])
 row('next-trailing',[ONE,'--next'],[],[R(body=b'1')])
 row('next-empty-group',[ONE,'--next','--next','-sS'],[TWO],B2)
 row('next-exit-last-ok',['-f',ONE,*NX,'-f'],[TWO],[R(404,b'nf'),R(body=b'2')])
 row('next-exit-last-fail',[ONE,*NX,'-f'],[TWO],[R(body=b'1'),R(404,b'nf')])
 row('next-fail-early-first',['-f','--fail-early',ONE,*NX,'-f'],[TWO],[R(404,b'nf'),R(body=b'2')])
 row('next-fail-early-second',['-f',ONE,*NX,'-f','--fail-early'],[TWO],[R(404,b'nf'),R(body=b'2')])
 row('next-urlnum',['-w','%{urlnum}\n',ONE,*NX,'-w','%{urlnum}\n'],[TWO],B2)
 row('next-dump',['-D','h',ONE,*NX],[TWO],B2)
 row('next-s-scope',['-s',ONE,'--next','--no-progress-meter','-f'],[TWO],[R(body=b'1'),R(404,b'nf')],prefix=['-q','--http1.1'])
 row('next-remote-name-all',['--remote-name-all',ONE,*NX],[TWO],B2)
 return rows
