#!/usr/bin/env bash
# filmstrip.sh <url> <out.png> [width] [height] [ms ...]
# Screenshots the page at each virtual-time step (the page's own clock is advanced, so CSS and JS timers
# both move) and joins them left to right with the time under each frame.
set -euo pipefail
URL=${1:?url}; OUT=${2:?out.png}; W=${3:-1440}; H=${4:-900}; shift 4 2>/dev/null || shift $# || true
STEPS=("$@"); [ ${#STEPS[@]} -gt 0 ] || STEPS=(0 200 400 700 1000 1500 2500)
TMP=$(mktemp -d); FRAMES=()
for T in "${STEPS[@]}"; do
  F="$TMP/f-$T.png"
  chromium-browser --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
    --window-size="$W,$H" --screenshot="$F" --virtual-time-budget=$((T + 1)) "$URL" >/dev/null 2>&1
  magick "$F" -resize 480x -background '#f5f5f5' -gravity south -splice 0x30 -pointsize 20 -fill '#111' -annotate +0+4 "${T}ms" "$F"
  FRAMES+=("$F")
done
magick "${FRAMES[@]}" -background '#cccccc' -splice 6x0 +append "$OUT"
rm -rf "$TMP"; echo "$OUT"
