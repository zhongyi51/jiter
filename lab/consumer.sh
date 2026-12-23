set -euo pipefail
export BENCH=small
export TRAIN=consumer.txt
grep -E '^(dom|skip) ' data/train.txt >"data/$TRAIN"
if [[ "$MODE" == pgo ]];then
    for doc in electron twitter citm_catalog canada medium_response;do
        echo "jW $doc 12 0 none" >>"data/$TRAIN"
    done
fi
if [[ "$MODE" == no_big ]];then
    sed 's/cargo build --manifest-path/cargo build --no-default-features --manifest-path/' lab/compile.sh >out-compile.sh
    bash out-compile.sh "$MODE"
else
    bash lab/compile.sh "$MODE"
fi
for v in $VARS; do python3 lab/profile.py "out/$MODE/$v"; done
