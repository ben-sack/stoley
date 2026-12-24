#!/bin/bash
# Runs one harness check in the harness folder, under the GPU lock. usage: run.sh <harness folder> <script.mjs> [args...]
# The current hand.mjs, HandLayer.jsx and checks are copied in first, so edits here take effect.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); H=$1; shift
export PATH=$HOME/.nvm/versions/node/v22.22.2/bin:$PATH
[ -f "$H/RITUAL_COMMIT" ] || { echo "$H is not a harness folder"; exit 1; }
for f in hand.mjs HandLayer.jsx; do cmp -s "$HERE/$f" "$H/components/after-hours/$f" || cp "$HERE/$f" "$H/components/after-hours/$f"; done
cp "$HERE"/*.mjs "$H/"
cd "$H"; exec python3 "$HERE/../../gpu_lock.py" --label "hands: $1" -- node "$@"
