---
name: visual-diff
description: Use to check a UI build against its reference or design before calling it done, or to check an animation's timing; produces side-by-side screenshots at three widths and a time-stepped filmstrip.
---

Done means compared, not "looks fine". Uses local headless Chromium (never Google Chrome) and ImageMagick (`magick`).
Scripts live next to this file; replace `<dir>` with this skill's folder.

- **Side by side:** `bash <dir>/scripts/compare.sh <reference url|png> <build url> <out-dir> [height=1200]`
  writes `<out-dir>/compare-390.png`, `-810.png`, `-1440.png` (reference left, build right, labelled) and
  per-side files. Open each with Read and list every difference: spacing, type size and weight, colour,
  radius, alignment, missing states. Fix, rerun, repeat until none are left or the user accepts them.
- **Motion filmstrip:** `bash <dir>/scripts/filmstrip.sh <url> <out.png> [width=1440] [height=900] [ms list]`
  captures the page at each time step (default 0 200 400 700 1000 1500 2500 ms) in a strip. Compare the strip
  with the same strip of the reference: order of appearance, stagger gaps, overshoot, blur-to-sharp.
- Filmstrip accuracy: virtual time advances in coarse steps, so frames can skip mid-easing (a 500ms
  animation may show only its start and end). Trust order, stagger gaps and end state, not exact curves;
  read curves from `reference-extract`.
- For hover, scroll or click motion, use the Playwright MCP (`browser_hover`, `browser_take_screenshot`).
- Long pages: pass a taller height, or screenshot one section at a time. Remote references need network.
- State what was compared and what was not (hover, scroll-driven and video motion are not in a still).
