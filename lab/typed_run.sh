set -euo pipefail
export BENCH=typed
if [[ "$MODE" == pgo* ]];then
   export TRAIN=serde-train.txt
   : >data/serde-train.txt
   for doc in twitter electron citm_catalog canada medium_response;do
      for api in jM jI;do
        echo "$api $doc 12 0 none" >>data/serde-train.txt
      done
   done
   if [[ "$MODE" == pgo_mix ]];then
     for doc in twitter electron;do
       for api in jT jP;do
         echo "$api $doc 12 0 none" >>data/serde-train.txt
       done
     done
   fi
fi
bash lab/compile.sh "$MODE"
python3 lab/typed_check.py
