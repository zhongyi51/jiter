set -euo pipefail
mkdir -p exact
cp -r Cargo.lock Cargo.toml README.md .rustfmt.toml docs crates exact/
baseline=
for v in $VARS;do
  cp -r crates/jiter/src exact/crates/jiter/
  IFS=+ read -ra edits <<< "$v"
  for edit in "${edits[@]}"; do
    [[ "$edit" == base ]] || patch -p1 --fuzz=0 -d exact <"lab/edits/$edit.patch"
  done
  touch exact/crates/jiter/src/lib.rs
  cargo build --manifest-path diff/Cargo.toml --locked -j3 --release
  sum=$(diff/target/release/jsolo data/*.json |sha256sum |cut -d' ' -f1)
  echo "DIFF $v $sum"
  [[ -n "$baseline" ]] || baseline="$sum"
  [[ "$sum" == "$baseline" ]]
done
