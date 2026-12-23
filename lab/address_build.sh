set -euo pipefail
export BENCH=small TRAIN=address.txt
grep -E '^(dom|skip) ' data/train.txt >"data/$TRAIN"
export TAG=${TAG:-address} VARS="base wsfinal+signedbyte"
export LAYOUTS="${LAYOUTS:-1 3 4 7 11 14 16 19 23 26 34 42 65 76 87 106}"
export RUSTUP_TOOLCHAIN=1.88.0
mkdir -p "out/$TAG" "results/$TAG"
: >"out/$TAG/addresses.txt"
sed 's@lab/link.sh@lab/address_link.sh@g' lab/compile.sh >"out/$TAG/build.sh"
log=results/$TAG/x86-pgo_cold-1.88.0.log
rustc -vV >"$log"
LC_ALL=C lscpu | grep '^Model name:' >>"$log"
bash "out/$TAG/build.sh" pgo_cold >>"$log"
for v in $VARS;do
    cp "out/$TAG/$v" "out/$TAG/move$v"
    for seed in 0 $LAYOUTS; do
        for prefix in '' move; do
            f="out/$TAG/$prefix$v"
            if [[ $seed != 0 ]]; then f="$f.$seed";fi
            nm -SCn "$f" | awk -v f="${f##*/}" '/::skip_whitespace$|::take_value_recursive|StringDecoder as .*::decode$|^.*[ tT]+jsolo::(main|walk)$|::known_str$/{n=$NF;if ($0~/::take_value_recursive/)n="value";if ($0~/StringDecoder as /)n="decode";if(n=="jsolo::walk" && $2 < "0000000000000100") next;print "ADDR",f,$1,$2,n}' >> "$log"
        done
    done
    python3 lab/profile.py "out/$TAG/$v" >>"$log"
done
cp "out/$TAG/addresses.txt" "results/$TAG/addresses.txt"
