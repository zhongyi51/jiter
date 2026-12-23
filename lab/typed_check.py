"""Outside each timed program, compare record counts and projected text to Python."""
import json,os,subprocess
from pathlib import Path
cases=[tuple(c.split('/'))for c in os.environ['CASES'].split()]
style={'twitter':'text','cars':'Origin','emoji':'short_name','arm64':'Name','perfmon':'EventName','go':'ImportPath'}
def answer(k,m):
 b=Path('data',k+'.json').read_bytes()
 v=json.loads(b)
 if m in ('jM','jK'):return len(v)
 if m=='jI':return len(b)
 if k=='twitter':v=v['statuses']
 if k in ('electron','vscode','bitwarden'):v=v['packages']
 if m=='jT':return len(v)
 assert m=='jP'
 if k in style:values=[r[style[k]] for r in v]
 else:values=[r.get('version','') for r in v.values()]
 return sum(len(s.encode('utf-8'))for s in values)
req=''.join(f'{m} {k} 1 0 none\n'for k,m in cases)
ans=[answer(k,m)for k,m in cases]
base=Path('out')/os.getenv('TAG',os.environ['MODE'])
for v in os.environ['VARS'].split():
    rows=subprocess.check_output([base/v],text=True,input=req).splitlines()
    assert len(rows)==len(ans)
    for i,(s,a)in enumerate(zip(rows,ans)):
        assert int(s.split()[3])==a,(v,cases[i],s,a)
    print('VERIFIED',v,len(rows),'field byte totals and lengths')
