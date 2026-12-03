#!/usr/bin/env python3
"""Raw-socket witnesses for timeout fixture behavior, without either client."""
import importlib.util,pathlib,socket,sys,time
root=pathlib.Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('timeout_fixture',root/'tests/fixture.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
failed=[]
def check(name,fn):
 try:fn();print('PASS '+name,flush=True)
 except Exception as e:failed.append(name);print('FAIL '+name+' '+repr(e),flush=True)
GET=b'GET /x HTTP/1.1\r\nHost: x\r\n\r\n'
OK=b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK'
def held():
 server=f.Server([],held=True)
 try:
  with socket.socket() as sock:
   sock.settimeout(.1)
   try:sock.connect(('127.0.0.1',18783))
   except socket.timeout:pass
   else:raise AssertionError('held dial did not time out')
 finally:server.close()
def drip():
 server=f.Server([{'ops':[('drip',b'x',.01,3)]}])
 try:
  with socket.create_connection(('127.0.0.1',18780),timeout=1) as sock:
   sock.sendall(GET);got=b''
   while True:
    b=sock.recv(32)
    if not b:break
    got+=b
   assert got==b'xxx',got
 finally:server.close()
def nobody():
 server=f.Server([{'nobody':True,'send':OK}])
 try:
  with socket.create_connection(('127.0.0.1',18780),timeout=.2) as sock:
   sock.sendall(b'PUT /x HTTP/1.1\r\nHost: x\r\nContent-Length: 3\r\nExpect: 100-continue\r\n\r\n')
   got=b''
   while len(got)<len(OK):
    b=sock.recv(256)
    if not b:break
    got+=b
   assert got==OK,got
 finally:seen=server.close()
 assert seen['requests'][0]['body']==b''
def hold_noread():
 server=f.Server([{'nobody':True,'ops':[('hold-noread',)]}])
 try:
  with socket.create_connection(('127.0.0.1',18780),timeout=.1) as sock:
   sock.sendall(GET)
   try:b=sock.recv(1)
   except socket.timeout:pass
   else:raise AssertionError(('hold ended before fixture stop',b))
 finally:
  began=time.monotonic();server.close();assert time.monotonic()-began<1

def duration_band():
 line=lambda n:('curl: (28) Operation timed out after %s milliseconds with 3 out of 10 bytes received\n'%n).encode()
 row={'limits':[500]}
 want=line('N')
 for n in (500,501,1500):assert f.timeout_bytes(row,line(n))==want
 for bad in (line(499),line(1501),line(500)+line(501),b''):
  try:f.timeout_bytes(row,bad)
  except ValueError:pass
  else:raise AssertionError(('accepted wrong duration or count',bad))
 assert f.timeout_bytes({},line(500))==line(500)
 assert f.timeout_bytes({'limits':[500,500]},line(500)+line(501))==want+want
 # Numeric duration is the only replacement: the rest of the message stays exact.
 malformed=line(500).replace(b'3 out of 10',b'9 out of 99')
 assert f.timeout_bytes(row,malformed)==malformed.replace(b'500',b'N')
 refusal=b'curl: (7) Failed to connect to 127.0.0.1:18782 after 1 ms: Could not connect to server\n'
 assert f.timeout_bytes({'refusal':True},refusal)==refusal.replace(b'after 1 ms',b'after N ms')
for name,fn in [('fixture-held-dial',held),('fixture-drip',drip),('fixture-nobody',nobody),('fixture-hold-noread',hold_noread),('fixture-timeout-duration-band',duration_band)]:check(name,fn)
raise SystemExit(1 if failed else 0)
