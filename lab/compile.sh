set -euo pipefail
cfg=$1
host=$(rustc -vV | sed -n 's/^host: //p')
prof=$(rustc --print sysroot)/lib/rustlib/$host/bin/llvm-profdata
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 CARGO_PROFILE_RELEASE_LTO=false CARGO_INCREMENTAL=0
flags=${FLAGS:-}
case "$cfg" in
 thin*) export CARGO_PROFILE_RELEASE_LTO=thin ;;
 fat*) export CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 ;;
 aligned*) flags="$flags -Cllvm-args=-align-all-functions=6 -Cllvm-args=-align-loops=32" ;;
 eight*) export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=8 ;;
 native*) flags="$flags -Ctarget-cpu=native" ;;
esac
out=$PWD/out/${TAG:-$cfg}
mkdir -p "$out" source
export LLDBIN=$(rustc --print sysroot)/lib/rustlib/$host/bin/gcc-ld
export LAYOUTS=${LAYOUTS-'37 89 197 313 401 839'}
chmod +x lab/link.sh
cp Cargo.toml Cargo.lock README.md source/
cp -r crates source/
export CARGO_TARGET_DIR="$out/target"
bench=${BENCH:-lab}
name=jsolo
if [[ "$bench" == probe ]];then name=observer;fi
exe="$out/target/$host/release/$name"
build() {
    RUSTFLAGS="-Clinker-flavor=gcc -Clinker=$PWD/lab/link.sh $flags $1" cargo build --manifest-path "$bench/Cargo.toml" --release --target "$host" --locked -j3
}
for v in $VARS;do
    unset DEST
    cp -r crates/jiter/src source/crates/jiter/
    IFS=+ read -ra edits <<< "$v"
    for edit in "${edits[@]}";do
        [[ "$edit" == base ]] || patch -d source -p1 --fuzz=0 <"lab/edits/$edit.patch"
    done
    touch source/crates/jiter/src/lib.rs "$bench/src/main.rs"
    if [[ $cfg = pgo* ]];then
        mkdir -p "$out/profiles/$v"
        build "-Cprofile-generate=$out/raw"
        LLVM_PROFILE_FILE="$out/profiles/$v/%m.profraw" "$exe" <"data/${TRAIN:-train.txt}" > "$out/$v.train"
        "$prof" merge -o "$out/$v.profdata" "$out/profiles/$v"
        export DEST="$out/$v"
        build "-Cprofile-use=$out/$v.profdata"
    else
        export DEST="$out/$v"
        build ""
    fi
    cp "$exe" "$out/$v"
    size "$out/$v" | awk -v v="$v" 'NR==2{print "TEXT",v,$1}'
    for seed in 0 $LAYOUTS;do
        f=$out/$v; if [ "$seed" != 0 ];then f=$f.$seed;fi
        test -x "$f"
        if [[ -n ${FOCUS:-} && $seed != 0 && -f "$f.lds" ]];then
           objcopy -O binary --only-section=.text "$f" "$out/check.text"
           objcopy -O binary --only-section=.focus "$f" "$out/check.focus"
           test -s "$out/check.focus"
           if [[ -n ${LOCK_TABLE:-} ]];then
             objcopy -O binary --only-section=.rodata "$f" "$out/check.readonly"
             objcopy -O binary --only-section=.jump "$f" "$out/check.jump"
             test -s "$out/check.jump"
             echo "METRIC rodata ${f##*/} $(sha256sum "$out/check.readonly" | cut -d' ' -f1) $(sha256sum "$out/check.jump"|cut -d' ' -f1) $(sha256sum "$out/check.focus"|cut -d' ' -f1)"
           fi
           echo "Layout ${f##*/} $(sha256sum "$out/check.text" | cut -d' ' -f1) $(stat -c %s "$out/check.focus")"
        fi
        nm -SCn "$f" | awk -v f="${f##*/}" '/::skip_whitespace$|::take_value_recursive|>::object_key|::decode_key$|StringDecoder as .*::decode$|StringDecoderRange as .*::decode$|^.*[ tT]+(jsolo|observer)::main$/{n=$NF;if ($0~/::take_value_recursive/)n="value";if ($0~/>::object_key/)n="objkey";if ($0~/::decode_key$/)n="key";if ($0~/StringDecoder as /)n="decode";if ($0~/StringDecoderRange as /)n="range";print "SYM",f,$1,$2,n}'
    done
done
