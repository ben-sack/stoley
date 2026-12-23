#!/bin/bash
# scene_raw.glb -> runtime GLB (webp textures, meshopt geometry) + lightmaps. usage: postprocess.sh <build dir>; PY=python with pillow+numpy
set -euo pipefail
cd "$(dirname "$0")"; B=${1:-build}; P=../../public/after-hours; G="npx --prefix ../.. gltf-transform"
${PY:-python3} encode_lightmaps.py "$B" "$P/textures" ../../lib/after-hours/scene-data.json &
$G dedup "$B/scene_raw.glb" "$B/s1.glb" >/dev/null
$G prune "$B/s1.glb" "$B/s1.glb" --keep-attributes true --keep-leaves true >/dev/null
$G resize "$B/s1.glb" "$B/s2.glb" --width 1024 --height 1024 --pattern "*{sconce,potted,side_table}*" >/dev/null
$G webp "$B/s2.glb" "$B/s3.glb" --quality 82 >/dev/null
$G meshopt "$B/s3.glb" "$P/models/listening-corner.glb" --level medium >/dev/null
wait; ls -la "$P/models" "$P/textures"
