#!/bin/bash
set -euo pipefail
args=("$@")
cc -B"$LLDBIN" -fuse-ld=lld "$@"
for ((i=0;i<$#;i++));do
    if [[ ${args[i]} == -o ]];then bin=${args[i+1]};break;fi
done
if [[ -z ${DEST:-} || ${bin##*/} != libjiter_python*.so ]];then exit 0;fi
cp "$bin" "$DEST/reference.elf"
n=0
for seed in $LAYOUTS;do
    dir="$DEST.$seed"
    mkdir -p "$dir"
    args[i+1]="$dir/jiter.so"
    options=()
    if (( n < ${PY_FIXED:-4} ));then
        offset=$((n*16))
        script="$dir/focus.lds"
        printf 'SECTIONS { .focus : ALIGN(512) { . += %d; *(.text.*5parse15skip_whitespace*) . = ALIGN(512); } } INSERT AFTER .text;\n' "$offset" >"$script"
        if [[ -n ${LOCK_TEXT:-} ]];then
            if [[ -n ${LOCK_TABLE:-} ]];then
              printf 'SECTIONS { .jump : ALIGN(256) { BYTE(0); *(.rodata.*5parse15skip_whitespace*) . = ALIGN(256); } } INSERT AFTER .rodata;\n' >> "$script"
            fi
            printf 'SECTIONS { .gap : { BYTE(0); . = ALIGN(4096); } } INSERT BEFORE .text;\n' >> "$script"
        fi
        options=("-Wl,-T,$script")
    fi
    cc -B"$LLDBIN" -fuse-ld=lld "${args[@]}" "${options[@]}" "-Wl,--call-graph-profile-sort=none,--shuffle-sections=.text.*=$seed"
    n=$((n+1))
done
