#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p src bin results
cp -r ../crates ../Cargo.toml ../Cargo.lock ../README.md src/
python3 fixtures.py
export CARGO_TARGET_DIR="$PWD/target"
for model in base mask hybrid scalar_fast; do
    case "$model" in
        mask) patch -d src -p1 < arm-mask.patch ;;
        hybrid) patch -d src -p1 < fast-path.patch ;;
        scalar_fast) patch -d src -R -p1 < arm-mask.patch ;;
    esac
    cargo build --release --locked --manifest-path app/Cargo.toml
    cp target/release/iter-bench "bin/$model"
done
export CASES="sentence unicode esc paired spaced variable grouped shuffled keys string_array shortascii ascii1k unicode_dense"
for mode in skip bytes str; do
    echo "Mode $mode"
    MODE="$mode" python3 bench.py "$mode" 24 base mask hybrid scalar_fast
done
