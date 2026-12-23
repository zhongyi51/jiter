set -euo pipefail
export JSON_CASES=$PWD/json-cases
(
 cd "$JSON_CASES"
 python3 -m generate
 cargo run --locked -q --release --manifest-path check/rust/Cargo.toml -- --write
)
test -s json-cases/cases.json
echo "CORRECT json-cases $(find json-cases/cases -type f -name '*.json' | wc -l)"
for edit in $TEST_PATCHES;do
 patch -p1 --fuzz=0 <"lab/edits/$edit.patch"
done
mkdir -p target
git diff -- crates/jiter/src >target/changed.diff
test -s target/changed.diff
export MUTANTS_JOBS=2 CARGO_BUILD_JOBS=3
export MUTANTS_COMMENTS=check
echo "MUTANTS version $(cargo mutants --version) $(cargo nextest --version|head -1)"
python3 scripts/mutants.py --in-diff target/changed.diff --list | sed 's/^/MUTANTS list /'
code=0
python3 scripts/mutants.py --in-diff target/changed.diff || code=$?
echo "MUTANTS result $code"
for file in missed caught timeout unexplained unexplained-timeout;do
 f=mutants.out/$file.txt
 if [[ -f "$f" ]];then
   echo "MUTANTS $file $(wc -l <"$f")"
   if [[ $file != caught ]];then sed "s/^/MUTANTS $file /" "$f";fi
 fi
done
echo "CHECK mutants $code"
exit "$code"
