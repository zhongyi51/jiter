#!/bin/bash
set -euo pipefail
# Keep identical object files for all link orders.
args=("$@")
for ((i=0;i<$#;i++)); do
    if [[ ${args[i]} == -o ]]; then bin=${args[i+1]}; break; fi
done
cc -B"$LLDBIN" -fuse-ld=lld "$@"
if [[ -n ${DEST:-} && ${bin##*/} == jsolo* ]]; then
   for seed in $(seq 1 "$SEEDS"); do
      args[i+1]="$DEST.$seed"
      cc -B"$LLDBIN" -fuse-ld=lld "${args[@]}" "-Wl,--call-graph-profile-sort=none,--shuffle-sections=.text.*=$seed"
   done
fi
