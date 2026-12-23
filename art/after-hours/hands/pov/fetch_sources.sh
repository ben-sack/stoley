#!/bin/bash
# Downloads the four public hands of the second comparison, each into its own new folder, at fixed revisions. Runs nothing from them.
# usage: fetch_sources.sh [parent folder]        An existing folder is left alone.
set -euo pipefail
OUT=${1:-${AH_ASSETS:-$HOME/Projects/stoley-assets}/hands/sources}; mkdir -p "$OUT"
sha() { curl -fsSL "https://api.github.com/repos/$1/commits/$2" | python3 -I -c 'import json,sys; print(json.load(sys.stdin)["sha"])'; }
get() { # name, repository, branch, path prefix, files...
  local d=$OUT/$1 repo=$2 pre=$4 rev; [ -e "$d" ] && { echo "$d exists, skipped"; return; }
  rev=$(sha "$repo" "$3"); mkdir "$d"; echo "https://github.com/$repo/tree/$rev/$pre" > "$d/SOURCE.txt"; shift 4
  for f in "$@"; do mkdir -p "$d/$(dirname "$f")"; curl -fsSL --max-time 300 -o "$d/$f" "https://raw.githubusercontent.com/$repo/$rev/$pre/$f"; done
  (cd "$d" && find . -type f ! -name SHA256.txt -exec shasum -a 256 {} + > SHA256.txt); du -sh "$d"
}
get godot-xr-tools GodotVR/godot-xr-tools master addons/godot-xr-tools/hands License.md model/hand_l.gltf model/hand_r.gltf model/Hand_Nails_L.gltf model/Hand_Nails_R.gltf \
  textures/caucasian_realistic_baseColor.png textures/hands_normal.png textures/hands_occlusionRoughnessMetallic.png
get antonia Upliner/CharMorph-db master characters/antonia license.txt config.yaml char.blend metarig.blend joints/rigify.npz weights/rigify.npz textures/arms_albedo.png textures/body_bump.png textures/body_gloss.png
get reom Upliner/CharMorph-db master characters/reom config.yaml char.blend rigs.blend joints/rigify.npz weights/rigify.npz textures/settings.yaml textures/Reom_FingerNail.png \
  textures/4K/LightSkin_Arms_BaseColor.jpg textures/4K/Arms_ChannelPack.png
if [ ! -e "$OUT/mhr" ]; then
  mkdir "$OUT/mhr"; U=https://github.com/facebookresearch/MHR/releases/download/v1.2.2
  for f in mhr-assets-v1.json mhr-assets-v1-common.zip mhr-assets-v1-lod1.zip; do curl -fsSL --max-time 300 -o "$OUT/mhr/$f" "$U/$f"; done
  curl -fsSL -o "$OUT/mhr/LICENSE" https://raw.githubusercontent.com/facebookresearch/MHR/v1.2.2/LICENSE; echo "$U" > "$OUT/mhr/SOURCE.txt"
  (cd "$OUT/mhr" && shasum -a 256 * > SHA256.txt); du -sh "$OUT/mhr"
fi
