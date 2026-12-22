set -euo pipefail
cfg=$1
host=$(rustc -vV | sed -n 's/^host: //p')
prof=$(rustc --print sysroot)/lib/rustlib/$host/bin/llvm-profdata
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 CARGO_PROFILE_RELEASE_LTO=false CARGO_INCREMENTAL=0
if [[ $cfg = thin* ]];then export CARGO_PROFILE_RELEASE_LTO=thin;fi
if [[ $cfg = fat ]];then export CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1;fi
out=$PWD/out/$cfg
mkdir -p "$out"
export LLDBIN=$(rustc --print sysroot)/lib/rustlib/$host/bin/gcc-ld
export SEEDS=${SEEDS:-16}
chmod +x lab/link.sh
cd lab
mkdir -p ../source
cp Cargo.toml "$out/manifest"
cp ../Cargo.toml ../Cargo.lock ../README.md ../source/
cp -r ../crates ../source/
export CARGO_TARGET_DIR="$out/target"
exe="$out/target/$host/release/jsolo"
build() {
    RUSTFLAGS="-Clinker-flavor=gcc -Clinker=$PWD/link.sh $1" cargo build --release --target "$host" --locked -j3
}
for v in base some flag keys;do
    unset DEST
    src=../source/crates/jiter/src
    cp ../crates/jiter/src/{parse,string_decoder}.rs "$src/"
    if [[ $v = some || $v = keys ]];then patch -p1 -d ../source <some.patch;fi
    attr=never
    if [[ $v = flag || $v = keys ]];then attr=always;fi
    sed -i "/pub fn object_first</i\    #[inline($attr)]" "$src/parse.rs"
    grep -B1 'pub fn object_first<' "$src/parse.rs"
    touch "$src/lib.rs" src/main.rs
    sha256sum "$src"/{parse,string_decoder}.rs
    if [[ $cfg = *pgo ]];then
        mkdir -p "$out/profiles/$v"
        build "-Cprofile-generate=$out/raw"
        (cd .. && LLVM_PROFILE_FILE="$out/profiles/$v/%m.profraw" "$exe" <data/train.txt > "$out/$v.train")
        "$prof" merge -o "$out/$v.profdata" "$out/profiles/$v"
        "$prof" show "$out/$v.profdata" | head -10
        export DEST="$out/$v"
        build "-Cprofile-use=$out/$v.profdata"
    else
        export DEST="$out/$v"
        build ""
    fi
    cp "$exe" "$out/$v"
    size "$out/$v"
    test -f "$out/$v.$SEEDS"
    for f in "$out/$v" "$out/$v".[0-9]*;do
        nm -Cn "$f" | awk -v f="${f##*/}" '/::object_first|JiterMapAccess.*step$|::take_value_skip_recursive$|::next_key$|jsolo::main$/ {print "SYMBOL",f,$1,$3}'
    done
done
