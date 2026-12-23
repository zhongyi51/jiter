"""Fresh public documents, byte-for-byte, including maps with longer key names."""
from pathlib import Path
import json,re,hashlib,subprocess as sp
root=Path('data')
pat=re.compile(rb'"((?:[^"\\]|\\.)*)"\s*(:?)')
for k,(repo,rev,path,blob) in json.loads(Path('lab/keydocs.json').read_text()).items():
 f=root/(k+'.json')
 if not f.exists():
  sp.run(['curl','-fsSL','--retry','3','--max-time','60',f'https://raw.githubusercontent.com/{repo}/{rev}/{path}','-o',f],check=True)
 b=f.read_bytes()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==blob,(k,len(b))
 json.loads(b)
for path in sorted(root.glob('*.json')):
 b=path.read_bytes()
 keys=[(m[1],len(b)-m.start(1)) for m in pat.finditer(b)if m[2]]
 def ok(k):return k.isascii() and b'\\' not in k
 print('METRIC keys',path.stem,len(b),len(keys),sum(len(k)for k,_ in keys),*(sum(len(k)<x and d>=x and ok(k) for k,d in keys)for x in [8,16,32]),sum(not ok(k)for k,_ in keys),sum(len(k)>=32 for k,_ in keys),flush=True)
