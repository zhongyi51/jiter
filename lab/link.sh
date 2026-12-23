#!/bin/bash
set -euo pipefail
args=("$@")
cc -B"$LLDBIN" -fuse-ld=lld "$@"
for ((i=0;i<$#;i++)); do
    if [[ ${args[i]} == -o ]]; then bin=${args[i+1]}; break; fi
done
if [[ -n ${DEST:-} && (${bin##*/} == jsolo* || ${bin##*/} == observer*) ]]; then
   for seed in $LAYOUTS; do
      args[i+1]="$DEST.$seed"
      cc -B"$LLDBIN" -fuse-ld=lld "${args[@]}" "-Wl,--call-graph-profile-sort=none,--shuffle-sections=.text.*=$seed"
   done
fi
