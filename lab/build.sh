set -euo pipefail
cfg=$1
host=$(rustc -vV | sed -n 's/^host: //p')
prof=$(rustc --print sysroot)/lib/rustlib/$host/bin/llvm-profdata
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 CARGO_PROFILE_RELEASE_LTO=false CARGO_INCREMENTAL=0
if [[ $cfg = thin* ]];then export CARGO_PROFILE_RELEASE_LTO=thin;fi
out=$PWD/out/$cfg
mkdir -p "$out"
cd lab
mkdir -p ../source
cp Cargo.toml "$out/manifest"
cp ../Cargo.toml ../Cargo.lock ../README.md ../source/
cp -r ../crates ../source/
export CARGO_TARGET_DIR="$out/target"
exe="$out/target/$host/release/jsolo"
build() {
    RUSTFLAGS="$1" cargo build --release --target "$host" --locked -j3
}
for v in base inline scan both step shared;do
    src=../source/crates/jiter/src
    cp ../crates/jiter/src/{parse,string_decoder,serde}.rs "$src/"
    if [[ $v = inline || $v = both ]];then patch -p1 -d ../source <inline-object-key.patch;fi
    if [[ $v = scan || $v = both ]];then patch -p1 -d ../source <skip-strings.patch;fi
    if [[ $v = step || $v = shared ]];then patch -p1 -d ../source <"$v.patch";fi
    touch "$src/lib.rs" src/main.rs
    sha256sum "$src"/{parse,string_decoder,serde}.rs
    if [[ $cfg = *pgo ]];then
        mkdir -p "$out/profiles/$v"
        build "-Cprofile-generate=$out/raw"
        (cd .. && LLVM_PROFILE_FILE="$out/profiles/$v/%m.profraw" "$exe" <data/train.txt > "$out/$v.train")
        "$prof" merge -o "$out/$v.profdata" "$out/profiles/$v"
        "$prof" show "$out/$v.profdata" | head -10
        build "-Cprofile-use=$out/$v.profdata"
    else
        build ""
    fi
    cp "$exe" "$out/$v"
    size "$out/$v"
done
