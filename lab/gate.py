from pathlib import Path
p=Path('lab/src/main.rs')
s=p.read_text()
assert s.count('fn main() {')==1
p.write_text(s.replace('fn main() {', '''fn main() {
    let variant = std::env::var("LAB_GATE").unwrap_or_default();
    jiter::USE_FAST_KEY.store(matches!(variant.as_str(), "key" | "both"), std::sync::atomic::Ordering::Relaxed);
    jiter::USE_FAST_SPACE.store(matches!(variant.as_str(), "post" | "both"), std::sync::atomic::Ordering::Relaxed);'''))
p=Path('lab/compile.sh')
s=p.read_text()
s=s.replace('        LLVM_PROFILE_FILE="$out/profiles/$v/%m.profraw" "$exe" <"data/${TRAIN:-train.txt}" > "$out/$v.train"', '''        for impl in base both; do
            LAB_GATE="$impl" LLVM_PROFILE_FILE="$out/profiles/$v/$impl-%m.profraw" "$exe" <"data/${TRAIN:-train.txt}" > "$out/$v.$impl.train"
        done''')
assert 'for impl in' in s
p.write_text(s)
p=Path('lab/measure.py')
s=p.read_text()
s=s.replace("('base' if v=='aa' else v)","'gate'")
s=s.replace('subprocess.Popen([str(f)],stdin=', 'subprocess.Popen([str(f)],env={**os.environ,"LAB_GATE":v},stdin=')
assert "'gate'" in s
p.write_text(s)
