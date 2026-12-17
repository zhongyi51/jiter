import os, shutil, subprocess as sp, sys, tempfile, zipfile
from pathlib import Path

src = Path(__file__).resolve().parents[1]
out = Path.cwd()
pgo = 'pgo' in sys.argv
sp.run(['rustc','-Vv'],check=True)
with tempfile.TemporaryDirectory(dir=out) as d:
    tmp = Path(d)
    repo = tmp/'repo'
    shutil.copytree(src, repo, ignore=shutil.ignore_patterns('.git','target','__pycache__','runs'))
    env = dict(os.environ, CARGO_TARGET_DIR=str(tmp/'target'), CARGO_INCREMENTAL='0', PYO3_PYTHON=sys.executable)
    def run(args, cwd=repo, **extra):
        sp.run(args,cwd=cwd,env={**env,**extra},check=True)
    for side in ['pr','move']:
        if side == 'move':
            run(['git','apply','bench358b/move.patch'])
        dest = out/side
        dest.mkdir(exist_ok=True)
        if pgo:
            run(['maturin','build','--release','--pgo','--locked','-i',sys.executable,'--out',str(dest)],repo/'crates/jiter-python')
            with zipfile.ZipFile(next(dest.glob('*.whl'))) as z:
                z.extractall(dest)
        else:
            run(['cargo','build','--locked','--release'],repo/'bench358b')
            shutil.copy(tmp/'target/release/escape-bench',dest/'bench')
            run(['cargo','build','--locked','--release','-p','jiter-python'],PYO3_BUILD_EXTENSION_MODULE='1')
            shutil.copy(tmp/'target/release/libjiter_python.so',dest/'jiter.so')
        print(side,'ready',flush=True)
