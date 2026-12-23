#!/bin/bash
# One zone's scene_raw.glb -> runtime GLB (webp textures, meshopt geometry) + lightmaps + zone data. usage: postprocess.sh <zone> [build dir]
set -euo pipefail
cd "$(dirname "$0")"; Z=$1; B=${2:-build}/$Z; PUB=../../public/after-hours; P=$PUB/zones/$Z; G="npx --prefix ../.. gltf-transform"
PY=${PY:-${AH_ASSETS:-$HOME/Projects/stoley-assets}/venv/bin/python}
mkdir -p "$P" ../../lib/after-hours/zones
"$PY" encode_lightmaps.py "$B" "$P" "../../lib/after-hours/zones/$Z.json" & ENC=$!
$G dedup "$B/scene_raw.glb" "$B/s1.glb" >/dev/null
$G prune "$B/s1.glb" "$B/s1.glb" --keep-attributes true --keep-leaves true >/dev/null
$G resize "$B/s1.glb" "$B/s2.glb" --width 1024 --height 1024 --pattern "*{sconce,potted,side_table}*" >/dev/null
$G webp "$B/s2.glb" "$B/s3.glb" --quality 82 >/dev/null
node externalize.mjs "$B/s3.glb" "$B/s4.glb" "$B/scans.json" "$PUB/textures/shared"
$G meshopt "$B/s4.glb" "$P/model.glb" --level medium >/dev/null
wait $ENC; ls -la "$P" "$PUB/textures/shared"
