#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p src bin results
cp -r ../crates ../Cargo.toml ../Cargo.lock ../README.md src/
python3 fixtures.py
export CARGO_TARGET_DIR="$PWD/target"
build() {
    cargo build --release --locked --manifest-path app/Cargo.toml
    cp target/release/iter-bench "bin/$1"
}
build base
patch -d src -p1 < arm-mask.patch
build mask
patch -d src -R -p1 < arm-mask.patch
patch -d src -p1 < fast-path.patch
build scalar_fast
patch -d src -p1 < arm-mask.patch
build hybrid
arm=src/crates/jiter/src/simd/aarch64.rs
cp "$arm" mask.rs
for length in 2 4 8 12; do
    python3 - "$arm" "$length" <<'PY'
from pathlib import Path
import sys

s = Path("mask.rs").read_text()
s = s.replace("{CHAR_TYPE, CharType}", "{CHAR_TYPE, CharType, JSON_ASCII}")
target = "let next = &byte_chunk[pos];"
assert s.count(target) == 1
s = s.replace(target, """let pos = byte_chunk[..N]
                .iter()
                .position(|&byte| !JSON_ASCII[byte as usize])
                .unwrap_or(pos);
            let next = &byte_chunk[pos];""".replace("..N", ".." + sys.argv[2]))
Path(sys.argv[1]).write_text(s)
PY
    build "prefix$length"
done
export CASES="sentence unicode esc paired spaced variable grouped shuffled keys string_array shortascii ascii1k unicode_dense"
for mode in skip bytes str; do
    echo "Mode $mode"
    MODE="$mode" python3 bench.py "$mode" 24 base mask scalar_fast hybrid prefix2 prefix4 prefix8 prefix12
done
