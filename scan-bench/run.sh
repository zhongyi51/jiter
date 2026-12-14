#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
base=d430e2994de9cc28e6e4f2b919417c46fd8f1e67
head=eab89975df4e6f13a143d71c5adefeabfcaede5f
git fetch --no-tags --depth=1 origin "$base" "$head"
git diff --stat "$base" "$head"
git diff --exit-code "$base" "$head" -- crates/jiter/src/python.rs crates/jiter/src/py_string_cache.rs crates/jiter/src/simd/aarch64.rs crates/jiter/benches
work=$(mktemp -d)
cd "$work"
mkdir src bin
export CARGO_TARGET_DIR="$work/target"
export PYO3_PYTHON=$(command -v python3)
for p in /opt/hostedtoolcache/Python/3.13.*/arm64/bin/python3; do
    if [[ -x "$p" ]]; then export PYO3_PYTHON="$p"; fi
done
export LD_LIBRARY_PATH="$(dirname "$PYO3_PYTHON")/../lib:${LD_LIBRARY_PATH:-}"
"$PYO3_PYTHON" -V
for rev in "$base" "$head"; do
    git -C "$GITHUB_WORKSPACE" archive "$rev" | tar xf - -C src
    if [[ "$rev" = "$head" ]]; then
        touch src/crates/jiter/src/{string_decoder.rs,simd/x86_64.rs}
    fi
    (cd src && cargo bench -q --locked -p jiter -F python --bench python --no-run --message-format=json > "$work/build.jsonl")
    exe=$(python3 -c 'import json,sys; print(next(x["executable"] for x in map(json.loads,sys.stdin) if x.get("executable") and x["target"]["name"]=="python"))' < build.jsonl)
    cp "$exe" "bin/$rev"
    objcopy --dump-section ".text=$rev.text" "$exe" "$work/copy"
    sha256sum "$rev.text" "bin/$rev"
done
if cmp -s "$base.text" "$head.text"; then echo 'IDENTICAL .text'; else echo 'DIFFERENT .text'; fi
python3 - "$base" "$head" <<'PY'
from pathlib import Path
from statistics import median
import json, os, subprocess as sp, sys
base,head=sys.argv[1:]
root=Path.cwd()
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
prefix=['setarch','aarch64','-R']
if sp.run(prefix+['true']).returncode: prefix=[]
print('ASLR disabled:', bool(prefix), flush=True)
names=['python_parse_string_array'+s for s in ('','_unique','_not_cached','_unique_not_cached')]
rows=[]
for i in range(12):
    data={}
    for rev in ([base,head] if i%2==0 else [head,base]):
        dest=root/'out'/str(i)/rev
        args=prefix+[str(root/'bin'/rev),'--bench','^('+'|'.join(names)+')$','--noplot','--warm-up-time','0.2','--measurement-time','0.55','--sample-size','40','--nresamples','2000']
        job=sp.run(args,cwd='src/crates/jiter',env=dict(os.environ,CRITERION_HOME=str(dest)),capture_output=True,text=True)
        if job.returncode:
            print(job.stdout,job.stderr)
            job.check_returncode()
        data[rev]=[json.loads((dest/n/'new/estimates.json').read_text())['median']['point_estimate'] for n in names]
        print('SAMPLE',i,rev[:7],*[round(t,2) for t in data[rev]],flush=True)
    rows.append(data)
for j,name in enumerate(names):
    a,b=[[d[rev][j] for d in rows] for rev in [base,head]]
    gains=[100*(x/y-1) for x,y in zip(a,b)]
    print('SUMMARY',name,'base_ns',round(median(a),2),'head_ns',round(median(b),2),'paired_pct',round(median(gains),2),'wins',sum(t>0 for t in gains),'of',len(rows),'all_pct',[round(t,2) for t in gains])
PY
