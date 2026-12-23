set -euo pipefail
export BENCH=plain
mkdir -p plain/src
cp small/Cargo.toml small/Cargo.lock plain/
cp lab/plain.rs plain/src/main.rs
if [[ $MODE == pgo* ]];then
    export TRAIN=plain.txt
    : >data/plain.txt
    docs="electron twitter"
    if [[ $MODE == pgo_hold ]];then docs="bitwarden emoji";fi
    for d in $docs;do
        for m in jN jB;do echo "$m $d 12 0 none" >>data/plain.txt;done
    done
fi
bash lab/compile.sh "$MODE"
python3 lab/plain.py
