#!/bin/bash
# The browser hand from its sources, CPU only. usage: make_hand.sh <new work folder> <new output folder> [earlier work folder, to reuse its cloth]
set -euo pipefail
cd "$(dirname "$0")/../../.."; D=art/after-hours/hands; export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PATH=$HOME/.nvm/versions/node/v22.22.2/bin:$PATH
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python $D/export_hand.py -- "$1" ${3:+"$3"} 2>&1 | grep -vE '^(Blender|Read|$)'
[ -f "$1/raw.json" ] || exit 1
"${AH_ASSETS:-$HOME/Projects/stoley-assets}/venv/bin/python" -I $D/pack_data.py "$1"
node $D/pack.mjs "$1" "$2"
