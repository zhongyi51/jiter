"""Revisit the same linked images in independent processes. Emit raw and pooled samples."""
import sys, os, random, subprocess, math, statistics, json, hashlib
from pathlib import Path
from collections import defaultdict
cfg=sys.argv[1]
out=Path('out')/os.getenv('TAG',cfg)
cpu=int(os.getenv('PIN',min(os.sched_getaffinity(0))))
os.sched_setaffinity(0,{cpu})
prng=random.Random(int(os.environ['RNG']))
vs=os.environ['VARS'].split()
assert vs[0]=='base' and len(set(vs))==len(vs)
seeds=[0]+list(map(int,os.environ['LAYOUTS'].split()))
cases=[tuple(it.split('/')) for it in os.environ['CASES'].split()]
passes=int(os.getenv('PASSES','4'))
rounds=int(os.getenv('ROUNDS','10'))
duration=int(float(os.getenv('BATCH','4.5'))*1e6)
warm=int(os.getenv('WARM','2'))
py=bool(os.getenv('PY_WHEEL'))
vnames=['base','aa']+vs[1:]
print('PLAN',cfg,cpu,rounds*passes,duration,'revisited',*seeds)
print('VARS',*vnames)
print('REPEAT',passes,rounds,'python' if py else 'rust',flush=True)
gold=json.loads(Path('lab/answers.json').read_text())
sizes={}
checks={}
for k in sorted(set(k for k,a in cases)):
 b=Path('data',k+'.json').read_bytes()
 sizes[k]=len(b)
 print('INPUT',k,len(b),b.count(b'\t'),b.count(b'\n'),hashlib.sha256(b).hexdigest())
def start(v,seed):
 img=out/(('base' if v=='aa'else v)+('.'+str(seed) if seed else ''))
 exe=[str(img)]
 if py:exe=[sys.executable,'lab/python_worker.py',str(img)]
 return subprocess.Popen(exe,stdin=-1,stdout=-1,text=True,env={**os.environ,'PYTHONHASHSEED':'17'})
def tick(v,n):
 p=procs[v]
 print(api,doc,n,0,'none',file=p.stdin,flush=True)
 response=p.stdout.readline()
 assert response,(v,doc,api,n,p.poll())
 ns,r,t,h,z=map(int,response.split())
 assert ns>0 and z==n*h%(1<<64)
 if api in ('jD','jS') and doc in gold and doc!='go':assert gold[doc]==[r,t,h]
 if api in ('dom','skip','build','drop','owned','scratch') or (py and api in ('none','keys','all')):assert h==sizes[doc]
 if api=='jW':key=doc.removesuffix('mini').removesuffix('spaces'),api
 elif api in ('jD','jS'):key=doc,'projection'
 else:key=doc,api
 assert checks.setdefault(key,(r,t,h))==(r,t,h)
 return ns
allrows=defaultdict(list)
iters={}
for run in range(passes):
 combos=[(seed,doc,api) for seed in seeds for doc,api in cases]
 prng.shuffle(combos)
 for seed,doc,api in combos:
  key=seed,doc,api
  procs={v:start(v,seed)for v in prng.sample(vnames,len(vnames))}
  for v in procs:tick(v,1)
  if key not in iters:
   n=max(1,round(1500000/tick('base',1)))
   iters[key]=max(1,round(duration*n/tick('base',n)))
  it=iters[key]
  for _ in range(warm):
   for v in prng.sample(vnames,len(vnames)):tick(v,it)
  for i in range(rounds*(1 if seed else 2)):
   if i%2==0:order=prng.sample(vnames,len(vnames))
   elapsed={v:tick(v,it)for v in (order if i%2==0 else reversed(order))}
   allrows[key].append([elapsed[v]for v in vnames])
  for p in procs.values():p.stdin.close()
  for p in procs.values():assert p.wait()==0
 print('PASS',run+1,len(combos),flush=True)
for (seed,doc,api),rows in sorted(allrows.items()):
 it=iters[seed,doc,api]
 def change(i):
  ratios=[math.log((math.sqrt(r[0]*r[1])if i>1 else r[0])/r[i])for r in rows]
  return round(100*math.expm1(statistics.median(ratios)),4)
 base=round(statistics.median(math.sqrt(t[0]*t[1])for t in rows)/it,1)
 print('OBS',cfg,seed,doc,api,len(rows),base,*(change(i) for i in range(1,len(vnames))))
 print('SAMPLES',seed,doc,api,it,*(' '.join(map(str,row))for row in rows))
print('CHECK',len(checks),hashlib.sha256(repr(sorted(checks.items())).encode()).hexdigest())
