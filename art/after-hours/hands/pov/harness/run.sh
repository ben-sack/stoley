#!/bin/bash
# One harness check under the GPU lock, with the current files copied in first. usage: run.sh <harness folder> <script.mjs> [args...]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); H=$1; shift; export PATH=$HOME/.nvm/versions/node/v22.22.2/bin:$PATH
[ -f "$H/SITE_COMMIT" ] || { echo "$H is not a harness folder"; exit 1; }
for f in "$HERE/../pov.mjs" "$HERE/../track.mjs" "$HERE/../shape.mjs" "$HERE/../record-down-pov.json" "$HERE/PovLayer.jsx"; do t=$H/components/after-hours/$(basename "$f"); cmp -s "$f" "$t" || cp "$f" "$t"; done
cp "$HERE"/*.mjs "$H/"; cd "$H"; exec python3 "$HERE/../../../gpu_lock.py" --label "hands: $1" -- node "$@"
