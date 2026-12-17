import csv, hashlib, json, math, os, random, statistics, subprocess, sys, time
from pathlib import Path

if sys.argv[1:2] == ['worker']:
    side = Path(sys.argv[2]).resolve()
    sys.path.insert(0, str(side))
    import jiter
    assert Path(jiter.__file__).is_relative_to(side)
    fn = jiter.from_json
    docs = {}
    for line in sys.stdin:
        mode,k,ms = line.split()
        if k not in docs:
            docs[k] = Path('data', k+'.json').read_bytes()
        b = docs[k]
        assert fn(b) == json.loads(b) if int(ms)==0 else True
        fn(b)
        start = time.perf_counter_ns()
        n = 0
        while True:
            fn(b)
            n += 1
            elapsed = time.perf_counter_ns()-start
            if elapsed >= int(ms)*1000000:
                print(elapsed/n,flush=True)
                break
    sys.exit()

cpu = int(os.getenv('CPU', min(os.sched_getaffinity(0))))
os.sched_setaffinity(0, {cpu})
print('CPU',cpu,sys.version,flush=True)
d = Path('data')
d.mkdir(exist_ok=True)
base = Path(__file__).resolve().parents[1]/'crates/jiter/benches'
subprocess.run([sys.executable,base/'prepare_documents.py'], check=True)
public = ['twitter','citm_catalog','canada']
for k in public:
    (d/(k+'.json')).write_bytes((base/(k+'.json')).read_bytes())
def put(k,x):
    (d/(k+'.json')).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
rng = random.Random(861)
esc = '\r\n\t\\"'
put('dense',[esc*60]*1000)
put('shuffled',[''.join(rng.sample(esc*60,300)) for _ in range(1000)])
put('gap4',[''.join('abcd'+c for c in esc)*60]*1000)
put('crlf',['abcdefghijklmnopqrstuvwx\r\n'*12+str(i) for i in range(1200)])
put('plain',['abcdefghij'*30+str(i) for i in range(1000)])
put('mixed',[''.join('x'*rng.randrange(10)+rng.choice(esc+'\x00中') for _ in range(43)) for _ in range(1800)])
def nested(i):
    text=json.dumps({'id':i,'text':'note "a"\r\nline\tend','tags':['alpha','beta']})
    for _ in range(2):
        text=json.dumps({'payload':text})
    return text
put('nested',[nested(i) for i in range(2000)])
for k in ['rows','logs']:
    put(k,[dict(id=i,name='node-'+str(i%30),payload='request received' if k=='rows' else 'first\r\nsecond\r\n'+str(i),ok=True) for i in range(5000)])
arrays = ['dense','shuffled','gap4','crlf','plain','mixed','nested']
rows = ['rows','logs']
tests=[('python',k) for k in arrays+rows+public]
if 'pgo' not in sys.argv:
    tests += [('value',k) for k in arrays+rows+public]+[('strings',k) for k in arrays]+[('typed',k) for k in rows]+[('dom',k) for k in public]
sides=['pr','move']
proc={}
for side in sides:
    for mode in set(m=='python' for m,k in tests):
        cmd = [sys.executable,__file__,'worker',side] if mode else [side+'/bench']
        proc[side,mode]=subprocess.Popen(cmd,stdin=-1,stdout=-1,text=True,env=dict(os.environ,PYTHONHASHSEED='51'))
def call(side,m,k,ms):
    p=proc[side,m=='python']
    print(m,k,ms,file=p.stdin,flush=True)
    return float(p.stdout.readline())
scores={t:[] for t in tests}
for m,k in tests:
    for side in sides:
        call(side,m,k,0)
        call(side,m,k,5)
n=int(os.getenv('ROUNDS',12))
with open('raw.csv','w') as f:
    w=csv.writer(f)
    w.writerow(['mode','case','round','first','before_ns','after_ns'])
    for i in range(n):
        if i%2==0: flip={t:rng.randrange(2) for t in tests}
        for m,k in rng.sample(tests,len(tests)):
            order=sides if (flip[m,k]+i)%2 else sides[::-1]
            dt={s:call(s,m,k,14) for s in order}
            w.writerow([m,k,i,order[0],dt['pr'],dt['move']])
            scores[m,k].append(math.log(dt['pr']/dt['move']))
        f.flush()
for p in proc.values():
    p.stdin.close()
    assert p.wait()==0
print('mode input throughput_delta_pct wins')
for (m,k),v in scores.items():
    print('RESULT',m,k,round(math.expm1(statistics.median(v))*100,2),sum(x>0 for x in v),flush=True)
