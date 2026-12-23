# Link a second copy from the very same object files. Test-only shims live in the bench checkout.
set -euo pipefail
test "${FOCUS:-}" = scan
test "${LOCK_TABLE:-}" = 1
test "${LOCK_TEXT:-}" = 1
test "$VARS" = "base wsfinal"
cp lab/link.sh lab/link-original.sh
trap 'mv lab/link-original.sh lab/link.sh' EXIT
python3 - <<'PY'
from pathlib import Path
p=Path('lab/link.sh')
s=p.read_text()
cmd=next(l for l in s.splitlines() if '--shuffle-sections' in l)
s=s.replace('ALIGN(4096); } } INSERT BEFORE .text;', 'ALIGN(4096); . += 128; } } INSERT BEFORE .text;')
s=s.replace(cmd,cmd+r'''
      second="${DEST%/*}/shift${DEST##*/}.$seed"
      sed 's/ALIGN(4096); . += 128;/ALIGN(4096); . += 224;/' "$script" >"$second.lds"
      grep -q 'ALIGN(4096); . += 224' "$second.lds"
      args[i+1]="$second"
      opt=("-Wl,-T,$second.lds")
'''+cmd)
p.write_text(s)
PY
bash lab/compile.sh "$1"
out=out/${TAG:-$1}
for v in $VARS;do
    cp "$out/$v" "$out/shift$v"
    for seed in $LAYOUTS;do
        f=$out/shift$v.$seed
        test -x "$f"
        objcopy -O binary --only-section=.text "$f" "$out/check.text"
        objcopy -O binary --only-section=.focus "$f" "$out/check.focus"
        objcopy -O binary --only-section=.rodata "$f" "$out/check.readonly"
        objcopy -O binary --only-section=.jump "$f" "$out/check.jump"
        echo "METRIC rodata ${f##*/} $(sha256sum "$out/check.readonly"|cut -d' ' -f1) $(sha256sum "$out/check.jump"|cut -d' ' -f1) $(sha256sum "$out/check.focus"|cut -d' ' -f1)"
        echo "Layout ${f##*/} $(sha256sum "$out/check.text"|cut -d' ' -f1) $(stat -c %s "$out/check.focus")"
        nm -SCn "$f" | awk -v f="${f##*/}" '/::skip_whitespace$|StringDecoder as .*::decode$|StringDecoderRange as .*::decode$|^.*[ tT]+jsolo::main$/{n=$NF;if ($0~/StringDecoder as /)n="decode";if ($0~/StringDecoderRange as /)n="range";print "SYM",f,$1,$2,n}'
    done
done
if [[ -n ${GITHUB_ENV:-} ]];then
    echo "VARS=base wsfinal shiftbase shiftwsfinal" >>"$GITHUB_ENV"
fi
