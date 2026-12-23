"""Secondary validation with identical Go data on different GitHub worker images."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile
with tempfile.TemporaryDirectory() as d:
    env=dict(os.environ,GOOS='linux',GOARCH='amd64',GOAMD64='v3',CGO_ENABLED='0',
             GOTOOLCHAIN='go1.26.12',GOENV='off',GOCACHE=d,GOWORK='off',GOFLAGS='')
    env.pop('GOROOT',None)
    def go(*args):return subprocess.check_output(['go',*args],env=env)
    print(go('version').decode().strip())
    assert go('env','GOVERSION').strip()==b'go1.26.12'
    goroot=go('env','GOROOT').strip()
    b=go('list','-deps','-json','cmd/go').replace(goroot,b'/usr/local/go')
    # Cross-compiling from arm64 inserts the target directory in the command's output path.
    b=b.replace(b'"Target": "/usr/local/go/bin/linux_amd64/go"',b'"Target": "/usr/local/go/bin/go"')
    assert b'/workspace/' not in b and b'/home/' not in b and d.encode() not in b
    inp=b'[\n'+b.strip().replace(b'\n}\n{',b'\n},\n{')+b'\n]\n'
    v=json.loads(inp)
    print('HOLD go',len(inp),len(v),inp.count(b'\t'),hashlib.sha256(inp).hexdigest())
    assert hashlib.sha256(inp).hexdigest()=='c01e357096c403647d07d236002a0465b8d1d2e88145724fb00a562f282e9b08'
    Path('data').mkdir(exist_ok=True)
    Path('data/go.json').write_bytes(inp)
