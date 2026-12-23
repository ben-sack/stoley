#!/bin/bash
# Films from capture.mjs frames. usage: film.sh <frames folder> <out.mp4> <slowdown, 1 for real speed> [scale filter]
# The last frame is held for 0.7 s. No frame is interpolated: real speed needs 60, 120 or 240 captured frames per second.
set -euo pipefail
D=$1; OUT=$2; SLOW=$3; SCALE=${4:-null}
[ -e "$OUT" ] && { echo "$OUT exists"; exit 1; }
FPS=$(python3 -I -c "import json,sys; print(json.load(open(sys.argv[1]))['fps'])" "$D/times.json")
RATE=$((FPS / SLOW)); KEEP=$((RATE > 60 ? RATE / 60 : 1))
ffmpeg -v error -framerate "$RATE" -i "$D/%04d.jpg" -vf "select='not(mod(n,$KEEP))',setpts=N/($RATE/$KEEP)/TB,$SCALE,tpad=stop_mode=clone:stop_duration=0.7,format=yuv420p" \
  -r $((RATE / KEEP)) -c:v libx264 -crf 17 -preset slow -movflags +faststart "$OUT"
ffprobe -v error -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of csv=p=0 "$OUT"
