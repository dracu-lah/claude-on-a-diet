---
name: asset-prompts
description: Use when generating or briefing images, icons, characters or 3D-style objects for a UI (hero art, empty states, animated layers), so they share one art direction and can be animated.
---

1. **Art direction once per project.** Before any asset, write `assets/ART-DIRECTION.md`: subject style, camera angle, light
   direction, palette (hex), material, margin, background, and a "never" list. Every prompt reuses it word for word.
2. **One prompt per asset, kept in the repo** next to the file as `PROMPTS.md` (or `<name>.prompt.txt`). Fixed order:
   Use case, Asset type, Subject, Style, Composition (canvas, view, margin %, subject size %), Lighting,
   Background (true alpha, soft contact shadow only), Constraints (no text, no logos, no watermark, no extra objects).
3. **Built for animation = layers.** Generate or extract each moving part as its own transparent image on the same canvas
   (empty plate, body, face, eyes open, eyes shut, props). Same canvas size and registration so layers stack with no offsets.
   Ask for an "empty background layer" first, then extract each object, or edit one master image per layer.
4. **Check every output** (open it with Read): real alpha (no checkerboard or halo), edges inside the canvas, same angle
   and light as the others, no text, a recognisable silhouette at 48px. Regenerate the outlier; do not retouch around it.
5. **Ship:** WebP (lossy q90, lossless for graphics up to 512px, alpha kept; never lower the source quality of hero art),
   2x of the widest CSS width, `width` and `height` set, descriptive names (`bear-eyes-shut.webp`).
6. **Pair each asset with its motion** in a one-line note: which layer moves, by how much, how long, which easing.

Tools: the Figma MCP (`generate_image`, Weave models) or any image model the user names. Say which tool made which asset.
