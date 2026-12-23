from pathlib import Path
import subprocess as sp,json,os,re,hashlib
p=Path('data')
go=p/'go.json'
if not go.exists():
 env=dict(os.environ,GOOS='linux',GOARCH='amd64',GOAMD64='v3',CGO_ENABLED='0',GOTOOLCHAIN='local')
 sp.run(['go','version'],check=True)
 b=sp.check_output(['go','list','-deps','-json','cmd/go'],env=env)
 go.write_bytes(b'[\n'+b.strip().replace(b'\n}\n{',b'\n},\n{')+b'\n]\n')
rx=re.compile(rb'"(?:[^"\\]|\\.)*"|[ \r\n\t]+')
for k in ('go','twitter','electron'):
 b=(p/(k+'.json')).read_bytes()
 for fmt,buf in [('mini',rx.sub(lambda m:m[0] if m[0].startswith(b'"') else b'',b)),('spaces',b.replace(b'\t',b' '))]:
  assert json.loads(b)==json.loads(buf)
  (p/(k+fmt+'.json')).write_bytes(buf)
