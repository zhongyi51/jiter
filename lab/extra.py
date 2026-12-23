from pathlib import Path
import hashlib,json,re,sys
import subprocess as sp
root=Path('data')
files=json.loads(Path('lab/extra.json').read_text())
names=sys.argv[1:]
if '--locales' in names:
 files.update(json.loads(Path('lab/locale.json').read_text()))
 names.remove('--locales')
if '--holdout' in names:
 files.update(json.loads(Path('lab/holdout.json').read_text()))
 names.remove('--holdout')
for k,(repo,c,path,blob) in files.items():
 if names and k not in names:continue
 f=root/(k+'.json')
 if not f.exists():
  sp.run(['curl','-fsSL','--retry','3','--max-time','50','https://raw.githubusercontent.com/'+repo+'/'+c+'/'+path,'-o',f],check=True)
 b=f.read_bytes()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==blob,(k,len(b))
 v=json.loads(b)
 print('HOLD',k,len(b),b.count(b'\t'),b.count(b'\n'),hashlib.sha256(b).hexdigest())
