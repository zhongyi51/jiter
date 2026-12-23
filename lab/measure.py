import hashlib, json, math, os, random, statistics, subprocess, sys
from pathlib import Path
cfg=sys.argv[1]
root=Path('out')/os.getenv('TAG',cfg)
cpu=int(os.getenv('PIN',min(os.sched_getaffinity(0))))
os.sched_setaffinity(0,{cpu})
rng=random.Random(int(os.getenv('RNG','2053')))
base_docs='go twitter electron vscode bitwarden citm_catalog canada'.split()
control='gospaces gomini electronmini twittermini'.split()
more='freecad arm64'.split()
extra='unicode_dense string_array'.split()
def standard():
 return [(k,'jW') for k in base_docs+control+more]+[(k,m) for k in ('go','twitter','electron') for m in ('jD','jS','dom','skip')]
suites={
 'standard':standard(),
 'wide':standard()+[(k,'jW') for k in ['cldr','emoji','dicom']]+[(k,'dom') for k in ['cldr','emoji','bitwarden','citm_catalog']]+[(k,'jV') for k in ['twitter','electron']],
 'tune':[(k,'jW') for k in base_docs+more+['cldr','emoji','dicom']]+[(k,m) for k in ['twitter','electron'] for m in ['jS','jD','dom','skip','jV']]+[(k,'dom') for k in ['go','cldr','emoji','citm_catalog','bitwarden']],
 'whites':[(k,'jW') for k in base_docs+control+['freecad']]+[(k,m) for k in ('go','twitter','electron') for m in ('dom','skip')],
 'arm':[(k,'jW') for k in base_docs+more+['twittermini','electronmini','unicode_dense']]+[(k,m) for k in ('twitter','electron') for m in ['dom','jD','jS','skip','jV']]+[('bitwarden','dom'),('freecad','dom')],
 'test':[(k,m) for k in ('go','twitter','electron') for m in ['jW','dom','jV','jS','jD','skip']],
}
cases=[tuple(k.split('/')) for k in os.getenv('CASES','').split()] or suites[os.getenv('SUITE','standard')]
variants=os.environ['VARS'].split()
assert variants[0]=='base' and len(set(variants))==len(variants)
variants.insert(1,'aa')
seeds=[0]+list(map(int,os.getenv('LAYOUTS','37 89 197 313 401 839').split()))
rng.shuffle(seeds)
nr=int(os.getenv('ROUNDS','10'))
warm=int(os.getenv('WARM','2'))
batch=int(float(os.getenv('BATCH','2.7'))*1e6)
iso=os.getenv('ISOLATE','1')=='1'
raw=os.getenv('RAW','0')=='1'
print('PLAN',cfg,cpu,nr,batch,'isolated' if iso else 'mixed',*seeds)
print('VARS',*variants)
gold=json.loads(Path('lab/answers.json').read_text())
data={}
for k in sorted(set(k for k,m in cases)):
 b=Path('data/'+k+'.json').read_bytes()
 data[k]=len(b)
 print('INPUT',k,len(b),b.count(b'\t'),b.count(b'\n'),hashlib.sha256(b).hexdigest())
check={}
def bench(v,c,n):
 k,m=c
 p=procs[v]
 print(m,k,n,0,'none',file=p.stdin,flush=True)
 out=p.stdout.readline()
 assert out,(v,c,p.poll())
 ns,r,t,h,z=map(int,out.split())
 assert ns>0 and z==n*h%(1<<64),(v,c,out)
 if m in ('jD','jS') and k in gold and k!='go':
  assert gold[k]==[r,t,h],(v,c,out,gold[k])
 if m in ('dom','skip','build','drop'):
  assert h==data[k],(v,c,out)
 if m=='jW': key=k.removesuffix('spaces').removesuffix('mini'),m
 elif m in ('jD','jS'): key=k,'proj'
 else:key=c
 assert check.setdefault(key,(r,t,h))==(r,t,h),(v,c,out,check[key])
 return ns
def start(v):
 if os.getenv('PY_WHEEL'):
  directory=root/('base' if v=='aa' else v)
  if os.getenv('PY_RELINK'):
   if seed:directory=directory.with_name(directory.name+'.'+str(seed))
   env={**os.environ,'PYTHONHASHSEED':'17'}
  else:env={**os.environ,'PYTHONHASHSEED':str(seed or 17)}
  return subprocess.Popen([sys.executable,'lab/python_worker.py',str(directory)],stdin=-1,stdout=-1,text=True,env=env)
 f=root/(('base' if v=='aa' else v)+('.'+str(seed) if seed else ''))
 return subprocess.Popen([str(f)],stdin=-1,stdout=-1,text=True)
for seed in seeds:
 rounds=nr*(2 if not seed else 1)
 rng.shuffle(cases)
 for group in ([[c] for c in cases] if iso else [cases]):
  procs={v:start(v) for v in variants}
  it={}
  rows={c:[] for c in group}
  for c in group:
   for v in variants:bench(v,c,1)
   n=max(1,round(1300000/bench('base',c,1)))
   it[c]=max(1,round(batch*n/bench('base',c,n)))
   for j in range(warm):
    for v in rng.sample(variants,len(variants)):bench(v,c,it[c])
  for i in range(rounds):
   rng.shuffle(group)
   if i%2==0: orders={c:rng.sample(variants,len(variants)) for c in group}
   for c in group:
    ts={v:bench(v,c,it[c]) for v in (orders[c] if i%2==0 else reversed(orders[c]))}
    rows[c].append([ts[v] for v in variants])
  for v,p in procs.items():
   p.stdin.close()
   assert p.wait()==0
  for c,vals in sorted(rows.items()):
   def change(i):
    ratio=[math.log((math.sqrt(row[0]*row[1]) if i>1 else row[0])/row[i]) for row in vals]
    return round(100*math.expm1(statistics.median(ratio)),4)
   base=round(statistics.median(math.sqrt(t[0]*t[1]) for t in vals)/it[c],1)
   print('OBS',cfg,seed,*c,rounds,base,*(change(i) for i in range(1,len(variants))),flush=True)
   if raw:
    print('SAMPLES',seed,*c,it[c],*(' '.join(map(str,row)) for row in vals),flush=True)
print('CHECK',len(check),hashlib.sha256(repr(sorted(check.items())).encode()).hexdigest())
