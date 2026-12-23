import sys,re,subprocess as sp,collections
from pathlib import Path
for exe in sys.argv[1:]:
 d=sp.check_output(['objdump','-dC','--no-show-raw-insn',exe],text=True)
 blocks=[b for b in d.split('\n\n') if b and 'StringDecoder as ' in b.splitlines()[0] and '::decode>:' in b.splitlines()[0]]
 for b in blocks:
    z=[re.sub(r'^[\s\da-f]+:\s*','',r).replace('\t',' ') for r in b.splitlines()[1:] if ':'in r]
    c=collections.Counter(r.split()[0]for r in z if r)
    print('NEON counts',Path(exe).name,len(z),*(f'{m}={c[m]}'for m in ['cmeq','cmhi','cmgt','cmlt','shrn','orr','usra','umaxv','umaxp','sminv','eor']))
    keep=set()
    for i,r in enumerate(z):
        if r.startswith(('cmeq ','shrn ','umaxv ','umaxp ','sminv ')):
            keep.update(range(max(0,i-2),min(len(z),i+5)))
    for i in sorted(keep):print('NEON code',Path(exe).name,i,z[i][:99])
