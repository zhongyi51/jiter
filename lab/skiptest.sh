set -euo pipefail
mkdir -p skiptest/src exact
cp diff/Cargo.* skiptest/
cp lab/skiptest.rs skiptest/src/main.rs
cp -r Cargo.lock Cargo.toml README.md .rustfmt.toml docs crates exact/
ref=
for v in base deskip wsfinal+signedbyte+deskip;do
  cp -r crates/jiter/src exact/crates/jiter/
  IFS=+ read -ra edits <<< "$v"
  for edit in "${edits[@]}";do
      [[ "$edit" == base ]] || patch -p1 --fuzz=0 -d exact <"lab/edits/$edit.patch"
  done
  touch exact/crates/jiter/src/lib.rs
  cargo build --manifest-path skiptest/Cargo.toml --locked -j3 --release
  h=$(skiptest/target/release/jsolo|sha256sum|cut -d' ' -f1)
  echo "DIFF serde-skip $v $h"
  [[ -n "$ref" ]]||ref=$h
  test "$h" = "$ref"
done
echo VERIFIED serde-skip
