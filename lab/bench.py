import os, sys, subprocess, random, statistics, math, json, hashlib
from pathlib import Path
cfg = sys.argv[1]
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
gold=json.loads(Path('lab/answers.json').read_text())
for k in ('twitter','electron'):
    data=Path('data/'+k+'.json').read_bytes()
    assert hashlib.sha256(data).hexdigest()==json.loads(Path('lab/hashes.json').read_text())[k]
    print('INPUT',k,len(data),hashlib.sha256(data).hexdigest())
cases=[(k,m) for k in ['twitter','electron'] for m in ['dom','skip','jD','jS']]+[('unicode_dense','dom')]
variants=['base','aa','hint','flag','both','some','keys']
def bench(v,k,m,it):
    p=procs[v]
    print(m,k,it,0,'none',file=p.stdin,flush=True)
    ns,n,r,h,z=map(int,p.stdout.readline().split())
    if m in ['jD','jS']: assert [n,r,h]==gold[k],(k,m,n,r,h)
    else: assert h==Path('data/'+k+'.json').stat().st_size
    assert z==it*h%(1<<64)
    return ns/it
rng=random.Random(8907)
seeds=list(range(int(os.getenv('SEEDS','16'))+1))
rng.shuffle(seeds)
for seed in seeds:
    suffix='.'+str(seed) if seed else ''
    rounds=int(os.getenv('ROUNDS','18'))*(2 if seed==0 else 1)
    procs={v:subprocess.Popen(['out/'+cfg+'/'+('base' if v=='aa' else v)+suffix],stdin=-1,stdout=-1,text=True) for v in variants}
    times={c:[] for c in cases}
    its={}
    for k,m in cases:
        for v in variants: ns=bench(v,k,m,1)
        n=max(1,round(1200000/ns))
        its[k,m]=max(1,round(4700000/bench('base',k,m,n)))
    for i in range(rounds):
        rng.shuffle(cases)
        if not i%2: orders={c:rng.sample(variants,len(variants)) for c in cases}
        for c in cases:
            t={v:bench(v,*c,its[c]) for v in (orders[c] if not i%2 else reversed(orders[c]))}
            times[c].append([t[v] for v in variants])
    for p in procs.values():
        p.stdin.close()
        assert p.wait()==0
    for c,rows in sorted(times.items()):
        def score(i):
            return round(100*math.expm1(statistics.median(math.log((math.sqrt(row[0]*row[1]) if i>1 else row[0])/row[i]) for row in rows)),4)
        def paired(a,b):
            return round(100*math.expm1(statistics.median(math.log(row[b]/row[a]) for row in rows)),4)
        print('LAYOUT',cfg,seed,*c,rounds,*[round(statistics.median(x),2) for x in zip(*rows)],*(score(i) for i in range(1,len(variants))),paired(4,3),paired(4,2),paired(4,6),paired(2,5),flush=True)
