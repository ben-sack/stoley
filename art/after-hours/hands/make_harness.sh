#!/bin/bash
# A throwaway copy of the site at a ritual commit, with the hand added. Nothing in the repository is changed.
# usage: make_harness.sh <ritual commit> <model.glb baked from it> <hand folder from pack.mjs> <new folder>      Run from the worktree root.
set -euo pipefail
REV=$1; RECORDS=$(realpath "$2"); HAND=$(realpath "$3"); OUT=$4; HERE=$PWD/art/after-hours/hands/harness
[ -e "$OUT" ] && { echo "$OUT exists: give a new folder"; exit 1; }
mkdir -p "$OUT"; git archive "$REV" | tar -x -C "$OUT"
cp -cR node_modules "$OUT/node_modules"
M=$OUT/public/after-hours/zones/corner/model.glb
cp "$HERE"/*.mjs "$OUT/"; (cd "$OUT" && node merge_records.mjs "$M" "$RECORDS" "$OUT/merged.glb"); mv "$OUT/merged.glb" "$M"
mkdir -p "$OUT/public/after-hours/hands"; cp "$HAND"/* "$OUT/public/after-hours/hands/"
cp "$HERE/HandLayer.jsx" "$HERE/hand.mjs" "$OUT/components/after-hours/"
python3 -I - "$OUT/components/after-hours/ListeningCorner.tsx" <<'P'
import sys
f = sys.argv[1]; s = open(f).read(); a, b = "import { Target } from './corner/Target'\n", "      <Meters {...p} />\n"
assert a in s and b in s; open(f, 'w').write(s.replace(a, a + "import HandLayer from './HandLayer'\n").replace(b, b + "      <HandLayer />\n"))
P
git rev-parse "$REV" > "$OUT/RITUAL_COMMIT"; echo "ready: $OUT"
