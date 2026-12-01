#!/usr/bin/env python3
"""The first-light rows: GET/HEAD framing, output naming, headers and write-out."""

def cases():
 rows=[]
 for n in range(52):
  body=bytes((i*31+n)%256 for i in range(n*7))
  rows.append(dict(name=f'length-{n:02d}',body=body,mode='length',args=['-o','body'] if n%3==0 else []))
 for n in range(60):
  body=bytes((i*17+n)%256 for i in range(n*5))
  rows.append(dict(name=f'chunks-{n:02d}',body=body,mode='chunked',chunk=n%11+1,args=['-i'] if n%4==0 else [],trailers=n%3==0))
 for n in range(36):rows.append(dict(name=f'close-{n:02d}',body=(f'close {n}\n').encode()*n,mode='close',args=['-o','body'] if n%2 else []))
 for n in range(32):rows.append(dict(name=f'head-{n:02d}',body=b'not sent',mode='length',args=['-I']+(['-o','head'] if n%2 else []),status=200+n%4))
 for n in range(24):rows.append(dict(name=f'fail-{n:02d}',body=f'error {n}'.encode(),mode='length',status=400+n,args=['-f']+(['-i'] if n%2 else [])))
 for n in range(24):rows.append(dict(name=f'headers-{n:02d}',body=b'OK',mode='length',args=['-H',f'X-First: {n}','-H','Accept: custom','-H','X-Last: z','-A',f'fixture/{n}']))
 for n in range(20):rows.append(dict(name=f'remote-name-{n:02d}',body=b'file',mode='length',path=['/file.txt?q=2','/dir/','/a%20b%2Fc','/'][n%4],args=['-O']))
 for n in range(20):rows.append(dict(name=f'writeout-{n:02d}',body=b'body',mode='length',args=['-o','body','-w',['%{http_code}\n','%{size_download} %{size_upload}\n','%{method} %{http_version}\n','%{filename_effective}\n','%{num_headers} %{num_connects}\n'][n%5]]))
 rows += [dict(name='fail-output-preserve',mode='length',status=404,body=b'error',args=['-f','-o','body'],inputs={'body':b'previous'}),dict(name='empty-output-preserve',mode='empty',body=b'',args=['-o','body'],inputs={'body':b'previous'}),dict(name='fail-output-absent',mode='length',status=404,body=b'error',args=['-f','-o','body']),dict(name='empty-output-absent',mode='empty',body=b'',args=['-o','body']),dict(name='zero-output-truncate',mode='length',body=b'',args=['-o','body'],inputs={'body':b'previous'})]
 rows += [dict(name='empty-reply',mode='empty',body=b'',args=[]),dict(name='truncated',mode='truncated',body=b'abc',args=[]),dict(name='informational',mode='info',body=b'OK',args=['-i'])]
 for name,raw in FRAMING.items():
  rows.append(dict(name='framing-'+name,mode='raw',raw=raw,body=b'',args=[]))
  if name!='header-folded':rows.append(dict(name='framing-'+name+'-i',mode='raw',raw=raw,body=b'',args=['-i','-w','%{response_code} %{size_download} %{num_headers}']))
 return rows

# Literal responses, never repaired by the fixture. Folded headers have only a
# body/exit row here; the fields family compares their unfolded -i presentation.
_OK=b'HTTP/1.1 200 OK\r\n';_TE=_OK+b'Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n'
FRAMING={
 'length-letters':_OK+b'Content-Length: abc\r\nConnection: close\r\n\r\nOK',
 'length-negative':_OK+b'Content-Length: -1\r\nConnection: close\r\n\r\nOK',
 'length-plus':_OK+b'Content-Length: +2\r\nConnection: close\r\n\r\nOK',
 'length-empty':_OK+b'Content-Length: \r\nConnection: close\r\n\r\nOK',
 'length-trailing-space':_OK+b'Content-Length: 2 \r\nConnection: close\r\n\r\nOK',
 'length-list':_OK+b'Content-Length: 2, 2\r\nConnection: close\r\n\r\nOK',
 'length-leading-zero':_OK+b'Content-Length: 02\r\nConnection: close\r\n\r\nOK',
 'length-tab':_OK+b'Content-Length:\t2\t\r\nConnection: close\r\n\r\nOK',
 'length-huge':_OK+b'Content-Length: 99999999999999999999\r\nConnection: close\r\n\r\nOK',
 'length-max':_OK+b'Content-Length: 9223372036854775807\r\nConnection: close\r\n\r\nOK',
 'length-duplicate-same':_OK+b'Content-Length: 2\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'length-duplicate-differ':_OK+b'Content-Length: 2\r\nContent-Length: 3\r\nConnection: close\r\n\r\nOK',
 'length-second-bad':_OK+b'X-A: 1\r\nContent-Length: x\r\nConnection: close\r\n\r\nOK',
 'header-no-colon':_OK+b'Garbage\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'header-latin1':_OK+b'X-Name: Caf\xe9\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'header-folded':_OK+b'X-A: 1\r\n continued\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'te-and-length':_OK+b'Transfer-Encoding: chunked\r\nContent-Length: 50\r\nConnection: close\r\n\r\n2\r\nOK\r\n0\r\n\r\n',
 'te-uppercase':_OK+b'TRANSFER-ENCODING: CHUNKED\r\nConnection: close\r\n\r\n2\r\nOK\r\n0\r\n\r\n',
 'chunk-no-digits':_TE+b';ext\r\nOK\r\n0\r\n\r\n',
 'chunk-empty-line':_TE+b'\r\nOK\r\n0\r\n\r\n',
 'chunk-letters':_TE+b'zz\r\nOK\r\n0\r\n\r\n',
 'chunk-leading-space':_TE+b' 2\r\nOK\r\n0\r\n\r\n',
 'chunk-upper-hex':_TE+b'A\r\n0123456789\r\n0\r\n\r\n',
 'chunk-space-before-ext':_TE+b'2 ;x\r\nOK\r\n0\r\n\r\n',
 'chunk-trailing-space':_TE+b'2 \r\nOK\r\n0\r\n\r\n',
 'chunk-tab-ext':_TE+b'2\t;x\r\nOK\r\n0\r\n\r\n',
 'chunk-space-garbage':_TE+b'2 x\r\nOK\r\n0\r\n\r\n',
 'chunk-hex16-two':_TE+b'0000000000000002\r\nOK\r\n0\r\n\r\n',
 'chunk-hex17-two':_TE+b'00000000000000002\r\nOK\r\n0\r\n\r\n',
 'chunk-hex18-two':_TE+b'000000000000000002\r\nOK\r\n0\r\n\r\n',
 'chunk-hex18-f':_TE+b'FFFFFFFFFFFFFFFFFF\r\nOK\r\n0\r\n\r\n',
 'chunk-hex16-f':_TE+b'FFFFFFFFFFFFFFFF\r\nOK\r\n0\r\n\r\n',
 'chunk-hex17-big':_TE+b'10000000000000000\r\nOK\r\n0\r\n\r\n',
 'chunk-hex16-max':_TE+b'7FFFFFFFFFFFFFFF\r\nOK\r\n0\r\n\r\n',
 'chunk-missing-crlf':_TE+b'2\r\nOKXX0\r\n\r\n',
 'chunk-data-cr-only':_TE+b'2\r\nOK\rX0\r\n\r\n',
 'chunk-data-lf':_TE+b'2\r\nOK\n0\r\n\r\n',
 'chunk-all-lf':_TE+b'2\nOK\n0\n\n',
 'chunk-trailer-lf':_TE+b'2\r\nOK\r\n0\r\nX-T: 1\n\n',
 'eof-in-headers':_OK+b'Content-Length: 2\r\n',
 'eof-in-chunk-size':_TE+b'2\r\nOK\r\n',
 'eof-before-chunk-crlf':_TE+b'2\r\nOK',
 'eof-in-trailers':_TE+b'2\r\nOK\r\n0\r\nX-T: 1\r\n',
 'status-lf-only':b'HTTP/1.1 200 OK\nContent-Length: 2\nConnection: close\n\nOK',
 'status-mixed-lf':b'HTTP/1.1 200 OK\r\nContent-Length: 2\nConnection: close\r\n\nOK',
 'status-trailing-space':b'HTTP/1.1 200 \r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'reason-absent':b'HTTP/1.1 200\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'reason-latin1':b'HTTP/1.1 200 Caf\xe9\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'reason-control':b'HTTP/1.1 200 A\x01B\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK',
 'info-lf':b'HTTP/1.1 103 Early\nLink: x\n\nHTTP/1.1 200 OK\nContent-Length: 2\n\nOK',
}
