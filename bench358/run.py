"""Compare wall-clock parse+drop times on the same CPU, with balanced order."""
import csv
import hashlib
import json
import os
import random
import statistics as st
import subprocess as sp
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / 'out'
typed = root / 'typed'
suites = sys.argv[1:] or ['typed', 'docs']
rounds = int(os.getenv('ROUNDS', '10'))
if rounds < 2 or not set(suites) <= {'typed','docs'}:
    raise ValueError('Expected at least two rounds and suites typed and/or docs')
if hasattr(os, 'sched_getaffinity'):
    cpu = int(os.getenv('CPU', min(os.sched_getaffinity(0))))
    os.sched_setaffinity(0, {cpu})
    print('Pinned to CPU',cpu)
rng = random.Random(358)
sides = ['base','pr']
exe = lambda side,suite: out / (side+'-'+suite+('.exe' if os.name=='nt' else ''))
results = {}
logdir = Path(tempfile.mkdtemp(prefix='timing-',dir=out))
print(logdir, flush=True)

def save(key,side,i,ns,size):
    results.setdefault(key,{}).setdefault(side,{})[i] = ns
    writer.writerow([key,side,i,ns,size,size*1000/ns])
    f.flush()

def orders():
    values = [i%2 for i in range(rounds)]
    rng.shuffle(values)
    for i,x in enumerate(values):
        yield i, sides[::-1] if x else sides

def docs_ab():
    wd = Path((out/'documents-dir').read_text().strip())
    for i,order in orders():
        for side in order:
            home = logdir/f'{i}-{side}'
            with home.with_suffix('.log').open('w') as log:
                sp.run([exe(side,'docs'),'--bench','deserialize_','--warm-up-time','0.25',
                        '--measurement-time','0.60','--sample-size','20','--nresamples','3000','--noplot'],
                       cwd=wd,env=dict(os.environ,CRITERION_HOME=str(home)),check=True,stdout=log,stderr=sp.STDOUT)
            for key in ['twitter','citm_catalog','canada']:
                path = home/f'deserialize_{key}_jiter_serde/new/estimates.json'
                ns = json.loads(path.read_text())['median']['point_estimate']
                save(key,side,i,ns,(wd/'benches'/(key+'.json')).stat().st_size)
        print('docs',i+1,flush=True)

def typed_ab():
    cases = json.loads((typed/'cases.json').read_text())
    children = {s:sp.Popen([exe(s,'typed')],cwd=typed,stdin=sp.PIPE,stdout=sp.PIPE,text=True) for s in sides}
    def run(s,k,ms):
        p = children[s]
        print(k,ms,file=p.stdin,flush=True)
        n,t = map(int,p.stdout.readline().split())
        return n,t
    try:
        for k,c in cases.items():
            data = (typed/'data'/(k+'.json')).read_bytes()
            if hashlib.sha256(data).hexdigest()!=c['sha256'] or len(data)!=c['size']:
                raise ValueError('Wrong input '+k)
            if len({run(s,k,0) for s in sides})!=1:
                raise ValueError('Output mismatch '+k)
            for s in sides:
                run(s,k,100)
        for i,order in orders():
            for k in rng.sample(list(cases),len(cases)):
                for s in order:
                    n,t = run(s,k,200)
                    save(k,s,i,t/n,cases[k]['size'])
            print('typed',i+1,flush=True)
    finally:
        for p in children.values():
            p.stdin.close()
        if any(p.wait() for p in children.values()):
            raise RuntimeError('Benchmark process failed')

with (logdir/'walltime.csv').open('w') as f:
    writer = csv.writer(f)
    writer.writerow(['case','side','round','ns_per_doc','bytes','MBps'])
    for suite in suites:
        (typed_ab if suite=='typed' else docs_ab)()
        for k,r in results.items():
            a,b = r['base'],r['pr']
            dif = [(a[i]/b[i]-1)*100 for i in a]
            q = st.quantiles(dif,n=4,method='inclusive')
            print(f"{k:14} {st.median(a.values())/1e6:.3f} -> {st.median(b.values())/1e6:.3f} ms, "
                  f"{st.median(dif):+.1f}% throughput, IQR [{q[0]:+.1f}%,{q[2]:+.1f}%], {sum(x>0 for x in dif)}/{rounds} faster",flush=True)
