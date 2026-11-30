#!/bin/sh
# Phase 2: render the 5 s look test (night + day) at 1080x1920, 30 fps, and encode MP4s.
# Usage: sh library/environments/render_test.sh [night|day ...]   (default: night day)
set -e
cd "$(dirname "$0")/../.."
FF=$( [ -x /opt/ffmpeg7/bin/ffmpeg ] && echo /opt/ffmpeg7/bin/ffmpeg || echo ffmpeg )
mkdir -p output build/look
for TOD in ${@:-night day}; do
  OUT=build/look/$TOD
  rm -rf "$OUT"; mkdir -p "$OUT"
  START=$(date +%s)
  xvfb-run -a -s "-screen 0 1280x1024x24" blender -b --python library/environments/test_shot.py -- \
      --tod "$TOD" --frames 150 --out "$OUT" 2>&1 | grep -E "FRAME|RENDER_DONE|Error|Traceback" > "$OUT/render.log"
  END=$(date +%s)
  echo "$TOD wall time: $((END-START)) s for 150 frames" >> "$OUT/render.log"
  $FF -y -v error -framerate 30 -i "$OUT/%04d.png" -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p \
      -movflags +faststart "output/look-test-ocean-$TOD.mp4"
  cp "$OUT/0075.png" "output/look-test-ocean-$TOD-frame75.png"
  tail -2 "$OUT/render.log"
done
