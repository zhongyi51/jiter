import collections,os,sys,subprocess as sp,re
from pathlib import Path
cfg=sys.argv[1]
exe=Path("out")/cfg/"base"
sp.run(['cc','-shared','-O2','-fPIC','lab/sample.c','-o','sample.so'],check=True)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
samples={}
for k in ['bitwarden','twitter','arm64','citm_catalog','canada']:
 for m in (['jD','jS','skip','dom'] if k in ['bitwarden','twitter','arm64'] else ['skip','dom']):
    def run(it,env=None):
        return int(sp.check_output([exe],text=True,input=f'{m} {k} {it} 0 none\n',env=env).split()[0])
    count=max(2,round(3.2e9*5/run(5)))
    run(count,dict(os.environ,LD_PRELOAD=str(Path('sample.so').resolve()),SAMPLE_OUT='sample.txt'))
    samples[k,m]=collections.Counter(Path('sample.txt').read_text().split())
addrs=sorted(set.union(*(set(x) for x in samples.values())))
frames=sp.check_output(['addr2line','-e',exe,'-a','-i'],input=''.join(a+'\n' for a in addrs),text=True)
syms={}
for l in frames.splitlines():
 if l.startswith('0x'):
    addr='%x'%int(l,16);syms[addr]=[]
 elif '/jiter/src/' in l:
    syms[addr].append(l.split('/jiter/src/')[-1].split()[0])
 elif l.endswith('??:0') or l=='??:?':pass
 elif '/lab/src/' in l or 'main.rs:' in l:syms[addr].append('consumer')
 else:syms[addr].append('stdlib')
for (k,m),data in samples.items():
 lines=collections.Counter()
 for a,n in data.items():
    line=next((l for l in syms[a] if ':' in l),(syms[a] or ['other'])[0])
    lines[line]+=n
 print('PROFILE',cfg,k,m,sum(data.values()),' '.join(f'{l}={v}' for l,v in lines.most_common(90)),flush=True)
