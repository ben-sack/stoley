#!/bin/bash
# Rebuilds public/after-hours/hands/sleeve.bin from the arm and the change of record. Run it from the root of the checkout:
#   bash art/after-hours/hands/sleeve/make_sleeve.sh <arm data folder> <new work folder> [output file]
# The four sleeves settle side by side, on the processor only: about half a minute. BLENDER is the command that runs a script in Blender.
set -e
HERE=art/after-hours/hands/sleeve WORK=$2 OUT=${3:-public/after-hours/hands/sleeve.bin}
BLENDER=${BLENDER:-python $HOME/Projects/stoley-tools/ah-blender.py}
[ -n "$WORK" ] && [ ! -e "$WORK" ] || { echo "Give an arm data folder and a work folder that does not exist yet"; exit 1; }
node --no-deprecation $HERE/poses.mjs "$1" "$WORK"
jobs=()
for p in right-raised right-lowered left-raised left-lowered; do $BLENDER $HERE/sew.py -- "$WORK" $p > "$WORK/$p.log" 2>&1 & jobs+=($!); done
for j in "${jobs[@]}"; do wait $j || { tail -n 5 "$WORK"/*.log; exit 1; }; done
node --no-deprecation $HERE/pack.mjs "$WORK" "$OUT"
