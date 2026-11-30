#!/usr/bin/env python3
"""--output-dir and --create-dirs, with -o, -O, -D and -J. Most rows are ported
from measurements of the pinned oracle; the rest were first measured by this
family's capture. A row whose name ends in `-warn` runs with errors shown and
progress output off, so the warning before a failed open is part of its bytes."""

def R(status=200,body=b'body',hdrs=(),reason=b'Test'):
 h=b'HTTP/1.1 %d %s\r\n'%(status,reason)
 for k,v in hdrs:h+=k+b': '+v+b'\r\n'
 return h+b'Content-Length: %d\r\nConnection: close\r\n\r\n'%len(body)+body

def CD(value):return [(b'Content-Disposition',value)]
NAMED=CD(b'attachment; filename="named.txt"')
NP=['-q','--no-progress-meter','--http1.1']
OD={'od':None}

def cases():
 rows=[]
 def row(name,args,script=None,urls=None,**kw):rows.append(dict(name=name,args=args,script=[R()] if script is None else script,urls=urls or ['{A}/x'],**kw))
 # --output-dir is joined to the -o or -O name with a slash, literally.
 row('od-o',['--output-dir','od','-o','f'],inputs=OD)
 row('od-remote-name',['--output-dir','od','-O'],urls=['{A}/name.txt'],inputs=OD)
 row('od-missing',['--output-dir','missing','-o','f'])
 row('od-missing-warn',['--output-dir','missing','-o','f'],prefix=NP)
 row('od-missing-create',['--output-dir','missing/deeper','--create-dirs','-o','f'])
 row('od-missing-create-remote-name',['--output-dir','missing','--create-dirs','-O'],urls=['{A}/name.txt'])
 row('od-subpath-nocreate',['--output-dir','od','-o','sub/f'],inputs=OD)
 row('od-subpath-create',['--output-dir','od','--create-dirs','-o','sub/f'],inputs=OD)
 row('od-abs',['--output-dir','od','-o','/abs.txt','-w','%{filename_effective}'],inputs=OD)
 row('od-trailing-slash',['--output-dir','od/','-o','f'],inputs=OD)
 row('od-trailing-slash-w',['--output-dir','od/','-o','f','-w','%{filename_effective}'],inputs=OD)
 row('od-empty',['--output-dir','','-o','f'])
 row('od-dotdot',['--output-dir','od','-o','../esc.txt'],inputs=OD)
 row('od-file-not-dir',['--output-dir','afile','-o','f'],inputs={'afile':b'x'})
 row('od-w',['--output-dir','od','-o','f','-w','%{filename_effective}'],inputs=OD)
 row('od-twice',['--output-dir','a','--output-dir','od','-o','f'],inputs=OD)
 row('od-O-root',['--output-dir','od','-O'],urls=['{A}/'],inputs=OD)
 # Not for stdout, nor for -D.
 row('od-stdout',['--output-dir','od','-o','-'],inputs=OD)
 row('od-no-output',['--output-dir','od'],inputs=OD)
 row('od-D',['--output-dir','od','-D','h','-o','f'],inputs=OD)
 # --create-dirs makes every missing directory of the path before the transfer.
 row('create-dirs-basic',['--create-dirs','-o','a/b/c'])
 row('create-dirs-exists',['--create-dirs','-o','a/c'],inputs={'a':None})
 row('create-dirs-O',['--create-dirs','-O'],urls=['{A}/x/name.txt'])
 row('create-dirs-D',['--create-dirs','-D','d/h.txt','-o','f'])
 row('create-dirs-fail-404',['--create-dirs','-o','z/f','-f'],[R(404,b'nf')])
 row('create-dirs-empty-reply',['--create-dirs','-o','z/f'],[{'ops':[]}])
 row('create-dirs-dotdot',['--create-dirs','-o','n/../m/f'])
 row('create-dirs-umask077',['--create-dirs','-o','a/b/f'],umask=0o077)
 row('create-dirs-refused',['--create-dirs','-o','z/f'],[],['{R}/x'],prefix=['-q','-s','--http1.1'])
 # A path that cannot be opened.
 row('create-dirs-nocreate',['-o','a/b/c'])
 row('create-dirs-file-in-way',['--create-dirs','-o','afile/c'],inputs={'afile':b'x'})
 row('create-dirs-file-in-way-warn',['--create-dirs','-o','afile/c'],prefix=NP,inputs={'afile':b'x'})
 row('create-dirs-file-in-way-deep-warn',['--create-dirs','-o','afile/x/c'],prefix=NP,inputs={'afile':b'x'})
 # A directory that cannot be made stops before any request, without a retry.
 row('create-dirs-file-in-way-deep-w',['--create-dirs','-o','afile/x/c','-w','[%{filename_effective}]'],inputs={'afile':b'x'})
 row('create-dirs-file-in-way-deep-s',['--create-dirs','-o','afile/x/c'],prefix=['-q','-s','--http1.1'],inputs={'afile':b'x'})
 row('create-dirs-file-in-way-deep-D-warn',['--create-dirs','-D','afile/x/h','-o','f'],prefix=NP,inputs={'afile':b'x'})
 row('create-dirs-file-in-way-deep-retry-warn',['--create-dirs','-o','afile/x/c','--retry','1','--retry-all-errors','--retry-delay','0.001'],prefix=NP,inputs={'afile':b'x'})
 row('o-directory-warn',['-o','od'],prefix=NP,inputs=OD)
 # The count is the first write's: the status line with -i, the first chunk; with
 # nothing to write the open fails at the end, 23 without a line of its own.
 row('create-dirs-nocreate-include-warn',['-i','-o','a/b/c'],prefix=NP)
 row('create-dirs-nocreate-chunked-warn',['-o','a/b/c'],[b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n3\r\nabc\r\n2\r\nde\r\n0\r\n\r\n'],prefix=NP)
 row('create-dirs-nocreate-empty-warn',['-o','a/b/c','-w','[%{filename_effective}]'],[R(body=b'')],prefix=NP)
 # A name from Content-Disposition (-J) is joined too; its own directory part is dropped.
 row('J-output-dir',['--output-dir','od','-OJ'],[R(body=b'J',hdrs=NAMED)],inputs=OD)
 row('J-output-dir-create',['--output-dir','new','--create-dirs','-OJ'],[R(body=b'J',hdrs=NAMED)])
 row('J-output-dir-exists-warn',['--output-dir','od','-OJ'],[R(body=b'new',hdrs=NAMED)],prefix=NP,inputs={'od':None,'od/named.txt':b'old'})
 row('J-create-dirs-path',['-OJ','--create-dirs','-w','%{filename_effective}'],[R(body=b'J',hdrs=CD(b'attachment; filename="sub/x.txt"'))],['{A}/path/url-name.txt'])
 return rows
