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
for policy in slash quote slash4 quote4; do
    python3 - "$arm" "$policy" <<'PY'
from pathlib import Path
import sys

s = Path("mask.rs").read_text()
s = s.replace("{CHAR_TYPE, CharType}", "{CHAR_TYPE, CharType, JSON_ASCII}")
old = Path("../crates/jiter/src/simd/aarch64.rs").read_text()
start = old.index("            for (pos, next) in byte_chunk")
end = old.index("        }\n        index += SIMD_STEP;", start)
scalar = old[start:end]
start = s.index("            let pos = (special.trailing_zeros()")
end = s.index("        }\n        index += SIMD_STEP;", start)
mask = s[start:end]
if sys.argv[2].endswith("4"):
    mask = mask.replace("let next = &byte_chunk[pos];", """let pos = byte_chunk[..4]
                .iter()
                .position(|&byte| !JSON_ASCII[byte as usize])
                .unwrap_or(pos);
            let next = &byte_chunk[pos];""")
if sys.argv[2].startswith("slash"):
    condition = "unsafe { mask_to_u64(simd_eq_16(byte_vec, BACKSLASH_16)) } != 0"
else:
    condition = "unsafe { mask_to_u64(simd_eq_16(byte_vec, QUOTE_16)) } == 0"
def indent(code):
    return "".join("    " + line for line in code.splitlines(True))
s = (s[:start] + "            if " + condition + " {\n" + indent(scalar)
     + "            } else {\n" + indent(mask) + "            }\n" + s[end:])
Path(sys.argv[1]).write_text(s)
PY
    build "$policy"
done
export CASES="sentence unicode esc paired spaced variable grouped shuffled keys string_array shortascii ascii1k unicode_dense"
for mode in skip bytes str; do
    echo "Mode $mode"
    MODE="$mode" python3 bench.py "$mode" 24 base scalar_fast mask hybrid slash quote slash4 quote4
done
