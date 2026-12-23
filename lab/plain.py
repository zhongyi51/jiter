"""Cross-check projections against python.json outside the measurement."""
from pathlib import Path
import json,os,subprocess,collections
docs={'arm64':'Name','perfmon':'EventName','cars':'Origin','twitter':'text','go':'ImportPath','mime':'source','emoji':'short_name'}
def spec(doc):
    tree=json.loads(Path('data',doc+'.json').read_bytes())
    rows=tree['statuses'] if doc=='twitter' else tree.values() if doc=='mime' else tree if doc in docs else tree['packages'].values()
    key=docs.get(doc,'version')
    outside=[] if doc!='twitter'and doc in docs else [v for k,v in tree.items() if k!=('statuses'if doc=='twitter'else 'packages')]
    ignored=outside+[v for r in rows for k,v in r.items()if k!=key]
    return rows,key,ignored
def expected(doc):
    rows,key,ignored=spec(doc)
    size=acc=0
    for r in rows:
        if key not in r:continue
        data=r[key].encode()
        size+=len(data)
        h=2166136261
        for b in data:h=(h^b)*16777619%(1<<64)
        acc=(acc+h)%(1<<64)
    return [len(rows),size,acc]
if __name__=='__main__':
    cases=[c.split('/')for c in os.environ['CASES'].split()]
    inp=''.join(f'{k} {d} 1 0 none\n'for d,k in cases)
    ans=[expected(d)for d,k in cases]
    root=Path('out')/os.getenv('TAG',os.environ['MODE'])
    for v in os.environ['VARS'].split():
        got=subprocess.check_output([root/v],input=inp,text=True).splitlines()
        assert len(got)==len(cases)
        for case,r,e in zip(cases,got,ans):
            assert list(map(int,r.split()[1:4]))==e,(case,v,r,e)
        print('VERIFIED',v,'native skip',len(cases))
