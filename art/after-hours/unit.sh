#!/bin/bash
# Every node test under lib/after-hours, compiled into a fresh temporary folder. Run from the worktree root with Node 22.
# usage: unit.sh [name of a test file, without .test.ts ...]
set -eu
out=$(mktemp -d "${TMPDIR:-/tmp}/ah-unit.XXXXXXXX")
cat > "$out/tsconfig.json" <<END
{ "extends": "$PWD/tsconfig.json",
  "compilerOptions": { "outDir": "$out", "rootDir": "$PWD", "typeRoots": ["$PWD/node_modules/@types"], "incremental": false, "noEmit": false,
    "target": "ES2021", "module": "commonjs", "moduleResolution": "node", "resolveJsonModule": true },
  "include": ["$PWD/lib/after-hours/**/*.test.ts"] }
END
node_modules/.bin/tsc -p "$out"
mkdir "$out/@"; ln -s "$out/lib" "$out/@/lib"
[ -e "$out/art" ] || ln -s "$PWD/art" "$out/art"; ln -s "$PWD/art" "$out/@/art"          # the hands' motion is JavaScript that the site and its tools share
if [ $# -gt 0 ]; then files=(); for n in "$@"; do files+=("$(find "$out/lib" -name "$n.test.js")"); done; else IFS=$'\n' read -r -d '' -a files < <(find "$out/lib" -name '*.test.js' && printf '\0'); fi
NODE_PATH="$out:$PWD/node_modules" node --require "$PWD/art/after-hours/json-hook.cjs" --test "${files[@]}"
