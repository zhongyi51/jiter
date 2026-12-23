#!/bin/bash
# Preserve the linker's usual section order. Only the test binary uses this script.
set -euo pipefail
args=("$@")
cc -B"$LLDBIN" -fuse-ld=lld "$@"
for ((i=0;i<$#;i++)); do
   if [[ ${args[i]} == -o ]]; then bin=${args[i+1]}; break; fi
done
if [[ -z ${DEST:-} || ${bin##*/} != jsolo* ]]; then exit 0; fi
addr() { nm -SCn "$1" | awk '$NF=="jsolo::walk" && $2 > "0000000000000100" {print "0x"$1;}' ; }
relink() {
    local file="$1" pad="$2"
    printf 'SECTIONS { .gap : { BYTE(0); . = ALIGN(4096); . += %d; } } INSERT BEFORE .text;\n' "$pad" >"$file.lds"
    args[i+1]="$file"
    cc -B"$LLDBIN" -fuse-ld=lld "${args[@]}" "-Wl,-T,$file.lds"
}
relink "$DEST.debuglayout" 0
nominal=$(addr "$bin")
initial=$(addr "$DEST.debuglayout")
test -n "$nominal" && test -n "$initial"
echo "NOMINAL $DEST $nominal $initial" >>"${DEST%/*}/addresses.txt"
for key in $LAYOUTS;do
   # seed 1 matches the original walk's page offset on the CI runner.
   slot=$((0xCA0+32*(key-1)))
   for move in 0 128;do
       file="$DEST.$key"
       if [[ "$move" == 128 ]];then file="${DEST%/*}/move${DEST##*/}.$key";fi
       gap=$(((slot+move-initial)&4095))
       relink "$file" "$gap"
       current=$(addr "$file")
       echo "SLOT ${file##*/} $key $move $gap $current" >>"${DEST%/*}/addresses.txt"
       if (( ((current-slot-move)&4095) != 0 )); then echo "unexpected alignment $current";exit 1; fi
   done
done
