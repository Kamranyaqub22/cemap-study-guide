#!/bin/sh
# Render-speed test for a Mac (Apple Silicon): frames 1-30 of the Phase 2 night shot,
# full 1080x1920, Eevee on the Metal GPU. Prints seconds per frame and the estimated
# render time for a 72-second video (2160 frames at 30 fps).
#
#   sh render_test_mac.sh            # frames 1-30 (about 1-5 min on an M4)
#   sh render_test_mac.sh 60         # frames 1-60 instead
#   BLENDER=/path/to/Blender sh render_test_mac.sh
set -e
cd "$(dirname "$0")"
LAST=${1:-30}
OUT=build/mac_test/night
LOG=$OUT/render.log

# Find Blender
if [ -z "$BLENDER" ]; then
  if [ -x /Applications/Blender.app/Contents/MacOS/Blender ]; then
    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
  elif command -v blender >/dev/null 2>&1; then
    BLENDER=$(command -v blender)
  else
    echo "Blender not found. Install Blender 4.5 LTS into /Applications, or run:"
    echo "  BLENDER=/path/to/Blender.app/Contents/MacOS/Blender sh render_test_mac.sh"
    exit 1
  fi
fi
VER=$("$BLENDER" --version 2>/dev/null | head -1)
echo "Using: $VER  ($BLENDER)"
case "$VER" in *" 4.5"*) ;; *) echo "WARNING: this project targets Blender 4.5 LTS; results may differ." ;; esac
[ "$(uname -m)" = "arm64" ] || echo "WARNING: not running natively on Apple Silicon (uname -m = $(uname -m))."
[ -f assets/cache/polyhaven/kloppenheim_07_puresky/kloppenheim_07_puresky_2k.hdr ] || {
  echo "Textures missing in assets/cache/polyhaven - did the git clone finish?"; exit 1; }

rm -rf "$OUT"; mkdir -p "$OUT"
echo "Rendering frames 1-$LAST of the night shot at 1080x1920 (Eevee, 16 samples)..."
echo "(frame 1 is slower: it includes shader compilation, so it is left out of the average)"
START=$(date +%s)
"$BLENDER" -b --factory-startup --python library/environments/test_shot.py -- \
    --tod night --frames 150 --end "$LAST" --out "$OUT" 2>&1 \
  | tee "$OUT/blender_full.log" | grep --line-buffered -E "BUILD|FRAME|RENDER_DONE|GPU|Error|Traceback" | tee "$LOG"
END=$(date +%s)

grep -q RENDER_DONE "$LOG" || { echo "Render failed - see $OUT/blender_full.log"; exit 1; }

awk -v wall=$((END-START)) '
  /^FRAME/ { n++; t=$3; sub(/s$/,"",t); if (n==1) first=t; else { sum+=t; m++ } }
  END {
    avg = (m>0) ? sum/m : first
    f = 72*30; secs = f*avg
    printf "\n================ RESULT ================\n"
    printf "Frames rendered:          %d (plus scene build)\n", n
    printf "First frame (warm-up):    %.1f s\n", first
    printf "Average seconds/frame:    %.2f s  (frames 2-%d)\n", avg, n
    printf "Total wall time:          %d s\n", wall
    printf "5 s test shot (150 fr):   %.1f min\n", 150*avg/60
    printf "72 s video (%d frames):  %dh %02dm  (%.0f min)\n", f, int(secs/3600), int((secs%3600)/60), secs/60
    printf "(Cloud CPU box for comparison: about 26 s/frame = 15h 36m per video)\n"
    printf "=========================================\n"
  }' "$LOG"
echo "Frames saved in $OUT/ (open 0001.png to check the look matches)."
