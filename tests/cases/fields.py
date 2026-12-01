#!/usr/bin/env python3
"""Folded header lines and the field and header-block limits. A line that
starts with a space or tab continues the field before it: the earlier line
loses its trailing blanks, then one space and the continuation without its
leading blanks follow; the joined line is what -i and -D write and what the
counts see, even when the continuation arrives in a later read. Status and
field lines of 102,400 bytes or more are exit 100, trailer lines of 4,096 or
more exit 100 with their own message, chunk-size lines have no limit, and a
header block past 307,200 bytes is exit 56 after the line that crossed is
written. Fifteen rows are ported from the first measurement of the pinned
oracle under their own names, the rest from the field measurements
(fields-*)."""

OK=b'HTTP/1.1 200 OK\r\n'
TAIL=b'Content-Length: 2\r\nConnection: close\r\n\r\nOK'
TE=b'Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n'
FOLD=['-i','-w','\n%{num_headers} %{size_header}']
LIM=['-o','out','-w','%{http_code} %{size_header}']
BLOCK=['-o','out','-w','%{http_code} %{size_header} %{num_headers}']
BODY=['-o','out','-w','%{http_code} %{size_download}']

def filler(i,size):return b'X-%05d: '%i+b'b'*(size-11)+b'\r\n'

def block(total):
 """Status and field lines summing to `total` bytes, in 1,024-byte fillers
 and one filler cut to fit, then the two framing fields."""
 lines,left,i=[],total-17-19-19,0
 while left>=2048:lines.append(filler(i,1024));left-=1024;i+=1
 lines.append(filler(i,left))
 return OK+b''.join(lines)+TAIL

def trailer(n):return OK+TE+b'2\r\nOK\r\n0\r\n'+b'X-T: '+b't'*(n-7)+b'\r\n\r\n'

def cases():
 rows=[]
 def row(name,args,script,**kw):rows.append(dict(name=name,args=args,urls=kw.pop('urls',['{A}/x']),script=script,**kw))
 # The first measurement's rows.
 for n,fold in [('space',b'X-A: 1\r\n continued\r\n'),('tab',b'X-A: 1\r\n\tcontinued\r\n'),('many-spaces',b'X-A: 1\r\n    continued   \r\n'),
                ('two-folds',b'X-A: 1\r\n b\r\n c\r\n'),('empty-fold',b'X-A: 1\r\n \r\n'),('trailing-ws',b'X-A: 1  \r\n continued\r\n')]:
  row('fold-'+n,FOLD,[OK+fold+TAIL])
 row('fold-first',['-i'],[OK+b' continued\r\n'+TAIL])
 for n in (65536,102399,102400,102401,200000):
  row('line-%d'%n,LIM,[OK+b'X-L: '+b'a'*(n-7)+b'\r\n'+TAIL])
 for n,count in [('290k',290),('310k',310),('1100k',1100)]:
  row('block-'+n,BLOCK,[OK+b''.join(filler(i,1024) for i in range(count))+TAIL])
 # Folds: across reads, in -D, before an error, and in the fields howl reads.
 later={'ops':[('send',OK+b'X-A: 1\r\n'),('sleep',0.3),('send',b' continued\r\n'+TAIL)]}
 row('fields-fold-later-i',FOLD,[later])
 row('fields-fold-later-D',['-D','h','-o','out','-w','%{num_headers} %{size_header}'],[later])
 row('fields-fold-D',['-D','h','-o','out'],[OK+b'X-A: 1\r\n continued\r\n'+TAIL])
 row('fields-fold-then-nocolon-i',['-i'],[OK+b'X-A: 1\r\n continued\r\nBAD\r\n'+TAIL])
 row('fields-fold-content-length',['-w','\n%{size_download}'],[OK+b'Content-Length:\r\n 2\r\nConnection: close\r\n\r\nOKXYZ'])
 row('fields-fold-transfer-encoding',['-w','\n%{size_download}'],[OK+b'Transfer-Encoding:\r\n chunked\r\nConnection: close\r\n\r\n2\r\nOK\r\n0\r\n\r\n'])
 row('fields-fold-content-type',['-w','\n%{content_type}'],[OK+b'Content-Type: text/\r\n plain\r\n'+TAIL])
 row('fields-fold-location',['-L','-w','\n%{url_effective}'],
     [b'HTTP/1.1 302 Moved\r\nLocation: /a\r\n b\r\nContent-Length: 0\r\nConnection: close\r\n\r\n',
      b'HTTP/1.1 200 Test\r\nContent-Length: 3\r\nConnection: close\r\n\r\nend'],urls=['{A}/start'])
 # A reply that ends inside its header block still writes the held line.
 row('fields-eof-after-fold-i',FOLD,[{'send':OK+b'X-A: 1\r\n continued\r\n'}])
 row('fields-eof-after-field-D',['-D','h','-o','out','-w','%{num_headers} %{size_header}'],[{'send':OK+b'X-A: 1\r\n'}])
 # Line limits: the joined line, the status line, chunk-size and trailer lines.
 row('fields-fold-over-limit',BLOCK,[OK+b'X-L: '+b'a'*59993+b'\r\n '+b'b'*59997+b'\r\n'+TAIL])
 row('fields-line-102400-i',['-i'],[OK+b'X-L: '+b'a'*(102400-7)+b'\r\n'+TAIL])
 for n in (102399,102400):
  row('fields-status-%d'%n,BLOCK,[b'HTTP/1.1 200 '+b'R'*(n-15)+b'\r\n'+TAIL])
 row('fields-chunk-line-102400',BODY,[OK+TE+b'2;'+b'e'*(102400-4)+b'\r\nOK\r\n0\r\n\r\n'])
 row('fields-chunk-ext-1m',BODY,[OK+TE+b'2;'+b'e'*((1<<20)-4)+b'\r\nOK\r\n0\r\n\r\n'])
 for n in (4095,4096,102399,102400):
  row('fields-trailer-%d'%n,BODY,[trailer(n)])
 # The header block: its boundary counts the blank line; -i writes the line
 # that crosses; interim blocks count.
 for t in (307198,307200,307201):
  row('fields-block-%d'%t,BLOCK,[block(t)])
 row('fields-block-i',['-i'],[OK+b''.join(filler(i,1024) for i in range(310))+TAIL])
 big=b''.join(filler(i,1000) for i in range(200))
 row('fields-interim-block',BLOCK,[b'HTTP/1.1 100 Continue\r\n'+big+b'\r\n'+OK+big+TAIL])
 return rows
