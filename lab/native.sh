set -euo pipefail
export JSON_CASES=$PWD/json-cases
(
 cd "$JSON_CASES"
 python3 -m generate
 cargo run --locked --release -q --manifest-path check/rust/Cargo.toml -- --write
)
test -s json-cases/cases.json
echo "CORRECT json-cases $(find json-cases/cases -type f -name '*.json' | wc -l)"
bash lab/diff.sh
cd exact
export CARGO_BUILD_JOBS=3
cargo fmt --all --check
cargo check --locked -p jiter --no-default-features
cargo test --locked -p jiter --features serde -- --test-threads=2
cargo test --locked -p jiter --all-features --test python --test serde -- --test-threads=2
cargo clippy --locked -p jiter --features serde -- -D warnings
cargo clippy --locked -p jiter --all-features -- -D warnings
echo "CHECK complete $(rustc --version) $(uname -m)"
