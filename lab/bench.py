import os, sys, subprocess, random, statistics, math, json
from pathlib import Path
cfg = sys.argv[1]
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
gold=json.loads(Path('lab/answers.json').read_text())
docs=sorted(p.stem for p in Path('data').glob('*.json'))
cases=[(k,m) for k in docs for m in ['dom','skip']+(['jD','jS'] if k in gold else [])]
variants=['base','aa','direct','compact','combo','token','indent']
procs={v:subprocess.Popen(['out/'+cfg+'/'+('base' if v=='aa' else v)],stdin=-1,stdout=-1,text=True) for v in variants}
def bench(v,k,m,it):
    p=procs[v]
    print(m,k,it,0,'none',file=p.stdin,flush=True)
    ns,n,r,h,z=map(int,p.stdout.readline().split())
    if m in ['jD','jS']: assert [n,r,h]==gold[k],(k,m,n,r,h)
    else: assert h==Path('data/'+k+'.json').stat().st_size
    assert z==it*h%(1<<64)
    return ns
rng=random.Random(4213)
rounds=int(os.getenv('ROUNDS','24'))
times={c:[] for c in cases}
its={}
for k,m in cases:
    for v in variants: ns=bench(v,k,m,1)
    n=max(1,round(1500000/ns))
    its[k,m]=max(1,round(4300000*n/bench('base',k,m,n)))
for i in range(rounds):
    rng.shuffle(cases)
    if not i%2: orders={c:rng.sample(variants,len(variants)) for c in cases}
    for c in cases:
        order=orders[c] if not i%2 else reversed(orders[c])
        t={v:bench(v,*c,its[c]) for v in order}
        times[c].append([t[v] for v in variants])
for p in procs.values():
    p.stdin.close()
    assert p.wait()==0
for c in sorted(times):
    print('DATA',cfg,*c,its[c],*(','.join(map(str,row)) for row in times[c]))
    def score(i):
        return 100*math.expm1(statistics.median(math.log((math.sqrt(b*a) if i>1 else b)/row[i]) for row in times[c] for b,a in [row[:2]]))
    print('RESULT',cfg,*c,*(round(score(i),2) for i in range(1,len(variants))))
