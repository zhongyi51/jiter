set -euo pipefail
root=$PWD
export JITER_BENCH_SEED=45979 PYTHONHASHSEED=17
export JSON_CASES=$PWD/json-cases CARGO_BUILD_JOBS=3
opt=()
python3 -m venv "$PWD/pyenv"
source "$PWD/pyenv/bin/activate"
python -m pip install --disable-pip-version-check maturin==1.16.0 uv
echo "WHEEL $(python -V) $(maturin --version) $(uv --version)"
if [[ $MODE == py_pgo ]];then
    (cd json-cases; python -m generate)
    count=$(find json-cases/cases -name '*.json' | wc -l)
    echo "WHEEL json-cases $count"
    test "$count" -gt 1000
    opt+=(--pgo)
fi
mkdir -p source
cp -r Cargo.lock Cargo.toml README.md docs crates .rustfmt.toml pyproject.toml uv.lock source/
for v in $VARS; do
    cp -r crates/jiter/src source/crates/jiter/
    IFS=+ read -ra edits <<< "$v"
    for edit in "${edits[@]}";do
        [[ "$edit" == base ]] || patch --fuzz=0 -d source -p1 <"lab/edits/$edit.patch"
    done
    out="$root/out/$MODE/$v"
    mkdir -p "$out"
    if [[ -n ${PY_RELINK:-} ]];then
        host=$(rustc -vV | sed -n 's/^host: //p')
        export LLDBIN=$(rustc --print sysroot)/lib/rustlib/$host/bin/gcc-ld
        export CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_LINKER="$root/lab/pylink.sh"
        export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER="$root/lab/pylink.sh"
        chmod +x "$root/lab/pylink.sh"
        export DEST="$out"
    fi
    export CARGO_TARGET_DIR="$root/targets/$MODE/$v"
    (cd source/crates/jiter-python; maturin build --locked --release --out "$out" --interpreter "$(command -v python)" "${opt[@]}")
    python -m zipfile -e "$out"/*.whl "$out"
    so=$(find "$out" -name '*.so' | head -1)
    size "$so" | awk -v v="$v" 'NR==2 {print "TEXT", v, $1}'
    echo "WHEEL $v $(stat -c %s "$so") $(sha256sum "$so")"
    if [[ -n ${PY_RELINK:-} ]];then
        bash lab/pyscan.sh "$out" "$so"
    fi
    echo "keys twitter 1 0 none" | python lab/python_worker.py "$out"
done
