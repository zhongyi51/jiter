#!/bin/bash
set -euo pipefail
args=("$@")
cc -B"$LLDBIN" -fuse-ld=lld "$@"
for ((i=0;i<$#;i++)); do
    if [[ ${args[i]} == -o ]]; then bin=${args[i+1]}; break; fi
done
if [[ -n ${DEST:-} && (${bin##*/} == jsolo* || ${bin##*/} == observer*) ]]; then
   n=0
   for seed in $LAYOUTS; do
      args[i+1]="$DEST.$seed"
      opt=()
      if [[ -n ${FOCUS:-} ]] && (( n < ${LOCK_LIMIT:-9999} )); then
        script="$DEST.$seed.lds"
        offset=$((16*(n%4)))
        extent=512
        if [[ $FOCUS == scan ]];then pat='*(.text.*5parse15skip_whitespace*)'
        elif [[ $FOCUS == strings ]];then extent=16384;pat='*(.text.*13StringDecoder*21AbstractStringDecoder6decode*) *(.text.*13StringDecoder*21AbstractStringDecoder10decode_key*)'
        elif [[ $FOCUS == neon ]];then
            extent=8192
            offset=$((28*n%64))
            pat="*(.text.*13StringDecoder*21AbstractStringDecoder6decode*) BYTE(0); . = ALIGN(8192); . += $offset; *(.text.*18StringDecoderRange*21AbstractStringDecoder6decode*) BYTE(0);"
        else exit 2;fi
        printf 'SECTIONS { .focus : ALIGN(%d) { . += %d; %s . = ALIGN(%d); } } INSERT AFTER .text;\n' "$extent" "$offset" "$pat" "$extent" > "$script"
        if [[ -n ${LOCK_TEXT:-} ]];then
            if [[ -n ${LOCK_TABLE:-} ]];then
              if [[ $FOCUS == neon ]];then
                printf 'SECTIONS { .jump : ALIGN(4096) { BYTE(0); *(.rodata.*13StringDecoder*21AbstractStringDecoder6decode*) *(.rodata.*18StringDecoderRange*21AbstractStringDecoder6decode*) . = ALIGN(4096); } } INSERT AFTER .rodata;\n' >> "$script"
              else
                printf 'SECTIONS { .jump : ALIGN(256) { BYTE(0); *(.rodata.*5parse15skip_whitespace*) . = ALIGN(256); } } INSERT AFTER .rodata;\n' >> "$script"
              fi
            fi
            printf 'SECTIONS { .gap : { BYTE(0); . = ALIGN(4096); } } INSERT BEFORE .text;\n' >> "$script"
        fi
        opt=("-Wl,-T,$script")
        n=$((n+1))
      fi
      cc -B"$LLDBIN" -fuse-ld=lld "${args[@]}" "${opt[@]}" "-Wl,--call-graph-profile-sort=none,--shuffle-sections=.text.*=$seed"
   done
fi
