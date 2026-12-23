#!/bin/bash
set -euo pipefail
out=$1
so=$2
v=${out##*/}
text_hash() { objcopy -O binary --only-section=.text "$1" /dev/stdout | sha256sum | cut -d' ' -f1; }
test -f "$out/reference.elf"
test "$(text_hash "$out/reference.elf")" = "$(text_hash "$so")"
for seed in 0 $LAYOUTS;do
    f=$out/reference.elf
    name=$v
    focus=0
    if (( seed ));then
        f=$out.$seed/jiter.so
        name=$v.$seed
        if [[ -f $out.$seed/focus.lds ]];then
           focus=$(objcopy -O binary --only-section=.focus "$f" /dev/stdout | wc -c)
           test "$focus" -eq 512
           if [[ -n ${LOCK_TABLE:-} ]];then
             echo "METRIC rodata $name $(objcopy -O binary --only-section=.rodata "$f" /dev/stdout|sha256sum|cut -d' ' -f1) $(objcopy -O binary --only-section=.jump "$f" /dev/stdout|sha256sum|cut -d' ' -f1) $(objcopy -O binary --only-section=.focus "$f" /dev/stdout|sha256sum|cut -d' ' -f1)"
           fi
        fi
    fi
    echo "Layout $name $(text_hash "$f") $focus"
    nm -SCn "$f" | awk -v f="$name" '/::skip_whitespace$|StringDecoder as .*::decode$|::decode_int_chunk$|::parse_float$|::take_value_recursive|::take_value_py|::parse_python|::take_value$/{n=$NF;if ($0~/StringDecoder as /)n="decode";print "SYM",f,$1,$2,n}'
done
