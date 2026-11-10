#!/usr/bin/env bash
# compare.sh <reference url|png> <build url> <out-dir> [height]
# Reference left, build right, at 390 / 810 / 1440 wide.
set -euo pipefail
REF=${1:?reference url or png}; BUILD=${2:?build url}; OUT=${3:?out dir}; H=${4:-1200}
mkdir -p "$OUT"
shot() { # url|png width out
  if [[ -f "$1" && "$1" == *.png ]]; then magick "$1" -resize "${2}x" "$3"; return; fi
  chromium-browser --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
    --window-size="$2,$H" --screenshot="$3" --virtual-time-budget=6000 "$1" >/dev/null 2>&1
}
for W in 390 810 1440; do
  shot "$REF" "$W" "$OUT/ref-$W.png"
  shot "$BUILD" "$W" "$OUT/build-$W.png"
  magick \( "$OUT/ref-$W.png" -background '#f5f5f5' -gravity north -splice 0x34 -pointsize 22 -fill '#111' -annotate +0+4 "REFERENCE ${W}px" \) \
         \( "$OUT/build-$W.png" -background '#f5f5f5' -gravity north -splice 0x34 -pointsize 22 -fill '#111' -annotate +0+4 "BUILD ${W}px" \) \
         -background '#cccccc' -gravity north -extent "%[fx:max(w,u.w)]x%[fx:max(h,u.h)]" +append -bordercolor '#cccccc' -border 0 "$OUT/compare-$W.png" 2>/dev/null \
    || magick "$OUT/ref-$W.png" "$OUT/build-$W.png" +append "$OUT/compare-$W.png"
  echo "$OUT/compare-$W.png"
done
