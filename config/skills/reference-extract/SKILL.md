---
name: reference-extract
description: Use before building or restyling UI from a reference site or template, when the real spacing, type, colours, easings and keyframes must be read from the live page instead of guessed.
---

Read the numbers from the live reference with the Playwright MCP (`mcp__playwright__*`), never by eye.

1. `browser_navigate` to the reference. For each of 1440, 810 and 390 wide: `browser_resize`, wait for
   the load animation to finish, then `browser_evaluate` with the function in `extract.js` (next to this file).
2. Save each result as `design/reference/<site>/tokens-<width>.json` in the project, plus a one-line
   note with the URL and the date. Merge the three into a tokens file (CSS variables or Tailwind `@theme`) and
   put a comment on every value saying where it came from.
3. `blockedSheets` lists stylesheets the browser would not let the page read (cross-origin). Fetch each with
   `curl -sL <url>` and read its `@keyframes`, `@media` widths and easings from the text.
4. Report the motion first: animation names, durations, delays, easings, stagger gaps, and which element each
   belongs to. Scroll-driven or JS-driven motion will not show up here; say so, and read that script instead.

Copy structure and numbers, not branding, copy, logos or art. Fonts are often licensed: name a free match.
