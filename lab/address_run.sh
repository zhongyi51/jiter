set -euo pipefail
export TAG=${TAG:-address} VARS='base wsfinal+signedbyte movebase movewsfinal+signedbyte'
export LAYOUTS="${LAYOUTS:-1 3 4 7 11 14 16 19 23 26 34 42 65 76 87 106}"
export CASES="${CASES:-idna/jW arm64/jW emoji/jW twitter/jW electron/jW go/jW twitter/dom}"
export RNG=318178 PASSES=${PASSES:-3} ROUNDS=${ROUNDS:-10} WARM=2 BATCH=${BATCH:-4.6}
python3 lab/replicate.py "${POS_LABEL:-pgo_cold}"
