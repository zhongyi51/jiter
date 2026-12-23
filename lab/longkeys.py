"""Read two unmodified maps from the TypeScript version pinned in PixiJS and Bitwarden."""
import base64,hashlib,json,tarfile
from pathlib import Path
import subprocess as sp
root=Path('data')
url='https://registry.npmjs.org/typescript/-/typescript-5.9.3.tgz'
digest='jl1vZzPDinLr9eUt3J/t7V6FgNEw9QjvBPdysz9KfQDD41fQrC2Y4vKQdiaUpFT4bXlb1RHhLpp8wtm6M5TgSw=='
for d in ['pixi','bitwarden']:
    packages=json.loads((root/(d+'.json')).read_text())['packages']
    assert any(x.get('resolved')==url and x.get('integrity')=='sha512-'+digest for x in packages.values())
f=root/'typescript-5.9.3.tgz'
if not f.exists():sp.run(['curl','-fsSL','--retry','3','--max-time','90',url,'-o',f],check=True)
assert hashlib.sha512(f.read_bytes()).digest()==base64.b64decode(digest)
with tarfile.open(f,'r:gz') as t:
    for doc,lang in [('tsde','de'),('tszh','zh-cn')]:
        b=t.extractfile('package/lib/'+lang+'/diagnosticMessages.generated.json').read()
        d=json.loads(b)
        print('METRIC long keys',doc,len(b),len(d),sum(len(k)>=32 for k in d),max(map(len,d)),hashlib.sha256(b).hexdigest())
        (root/(doc+'.json')).write_bytes(b)
