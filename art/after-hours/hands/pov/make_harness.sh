#!/bin/bash
# A throwaway copy of the site at a commit, with the first-person hands added. The repository is not changed.
# usage: make_harness.sh <commit> <folder from pack.mjs> <new folder>        Run from the worktree root.
set -euo pipefail
REV=$1; HAND=$(realpath "$2"); OUT=$3; HERE=$PWD/art/after-hours/hands/pov; [ -e "$OUT" ] && { echo "$OUT exists: give a new folder"; exit 1; }
mkdir -p "$OUT"; git archive "$REV" | tar -x -C "$OUT"; cp -cR node_modules "$OUT/node_modules"
mkdir -p "$OUT/public/after-hours/hands-pov"; cp "$HAND"/* "$OUT/public/after-hours/hands-pov/"; cp "$HERE/harness/PovLayer.jsx" "$HERE/pov.mjs" "$HERE/track.mjs" "$HERE/shape.mjs" "$HERE/record-down-pov.json" "$OUT/components/after-hours/"; cp "$HERE"/harness/*.mjs "$OUT/"
python3 -I - "$OUT/components/after-hours/ListeningCorner.tsx" <<'E'
import sys
f = sys.argv[1]; s = open(f).read(); a, b = "import { Target } from './corner/Target'\n", "      <Meters {...p} />\n"
assert a in s and b in s; open(f, 'w').write(s.replace(a, a + "import PovLayer from './PovLayer'\n").replace(b, b + "      <PovLayer />\n"))
E
git rev-parse "$REV" > "$OUT/SITE_COMMIT"; echo "ready: $OUT"
