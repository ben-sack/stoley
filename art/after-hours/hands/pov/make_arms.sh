#!/bin/bash
# The first-person arms from their sources, on the processor only. usage: make_arms.sh <new work folder> <new output folder>        About a minute.
set -euo pipefail
cd "$(dirname "$0")/../../../.."; F=art/after-hours/hands/pov; W=$1; V=${AH_ASSETS:-$HOME/Projects/stoley-assets}/venv/bin/python
export OPENBLAS_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 PATH=$HOME/.nvm/versions/node/v22.22.2/bin:$PATH
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python $F/build_arm.py -- "$W" 2>&1 | grep -v '^Blender'
[ -f "$W/arm.npz" ] || exit 1
$V $F/order.py "$W" out; node $F/order.mjs "$W"; $V $F/order.py "$W" in
$V $F/fit_grips.py "$W" seeds
$V $F/fit_grips.py "$W" left polish > "$W/left.txt" & a=$!; $V $F/fit_grips.py "$W" right polish > "$W/right.txt" & b=$!; wait $a; wait $b
grep -hE '^(left|right)' "$W/left.txt" "$W/right.txt"
$V $F/pack_data.py "$W"; node $F/pack.mjs "$W" "$2"
