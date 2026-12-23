#!/bin/bash
# Run from the repo root. Compile into a fresh temporary folder and expose
# the site's @/lib alias to Node without adding a test runner dependency.
set -eu
out=$(mktemp -d "${TMPDIR:-/tmp}/ritual.XXXXXXXX")
cat > "$out/tsconfig.json" <<EOF
{
  "extends": "$PWD/tsconfig.json",
  "compilerOptions": {
    "outDir": "$out", "rootDir": "$PWD", "typeRoots": ["$PWD/node_modules/@types"],
    "incremental": false, "noEmit": false, "target": "ES2021",
    "module": "commonjs", "moduleResolution": "node"
  },
  "include": ["$PWD/lib/after-hours/ritual/ritual.test.ts"]
}
EOF
node_modules/.bin/tsc -p "$out"
mkdir "$out/@"
ln -s "$out/lib" "$out/@/lib"
NODE_PATH="$out:$PWD/node_modules" node --test "$out/lib/after-hours/ritual/ritual.test.js"
