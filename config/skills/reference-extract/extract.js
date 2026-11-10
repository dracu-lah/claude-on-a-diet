() => {
  const top = (map, n) => Object.entries(map).sort((a, b) => b[1] - a[1]).slice(0, n).map(([value, count]) => ({ value, count }));
  const tally = (map, key) => { if (key && key !== "none" && key !== "normal") map[key] = (map[key] || 0) + 1; };
  const rootVars = {};
  const keyframes = {};
  const widths = new Set();
  const blockedSheets = [];

  const walk = (rules) => {
    for (const rule of rules) {
      if (rule.type === CSSRule.KEYFRAMES_RULE) keyframes[rule.name] = rule.cssText;
      else if (rule.type === CSSRule.MEDIA_RULE) {
        for (const m of rule.conditionText.matchAll(/(min|max)-width:\s*([\d.]+)px/g)) widths.add(`${m[1]}-${m[2]}`);
        walk(rule.cssRules);
      } else if (rule.cssRules) walk(rule.cssRules);
      if (rule.selectorText && /^(:root|html|body)$/.test(rule.selectorText)) {
        for (const prop of rule.style) if (prop.startsWith("--")) rootVars[prop] = rule.style.getPropertyValue(prop).trim();
      }
    }
  };
  for (const sheet of document.styleSheets) {
    try { walk(sheet.cssRules); } catch { blockedSheets.push(sheet.href || "(inline, blocked)"); }
  }

  const colors = {}, backgrounds = {}, radii = {}, shadows = {}, gaps = {}, pads = {};
  const animated = [];
  const nameOf = (el) => el.tagName.toLowerCase() + (el.id ? `#${el.id}` : "") + (typeof el.className === "string" && el.className ? "." + el.className.trim().split(/\s+/).slice(0, 3).join(".") : "");
  for (const el of document.querySelectorAll("body *")) {
    const cs = getComputedStyle(el);
    if (cs.display === "none") continue;
    tally(colors, cs.color);
    if (cs.backgroundColor !== "rgba(0, 0, 0, 0)") tally(backgrounds, cs.backgroundColor);
    if (cs.borderRadius !== "0px") tally(radii, cs.borderRadius);
    tally(shadows, cs.boxShadow);
    tally(gaps, cs.gap === "normal" ? "" : cs.gap);
    if (cs.padding !== "0px") tally(pads, cs.padding);
    const hasAnim = cs.animationName !== "none";
    const hasTrans = cs.transitionDuration.split(",").some((d) => parseFloat(d) > 0);
    if (hasAnim || hasTrans) {
      animated.push({
        el: nameOf(el),
        animation: hasAnim ? { name: cs.animationName, duration: cs.animationDuration, delay: cs.animationDelay, easing: cs.animationTimingFunction, iterations: cs.animationIterationCount, fill: cs.animationFillMode } : undefined,
        transition: hasTrans ? { property: cs.transitionProperty, duration: cs.transitionDuration, delay: cs.transitionDelay, easing: cs.transitionTimingFunction } : undefined,
      });
    }
  }

  const type = {};
  for (const sel of ["h1", "h2", "h3", "h4", "p", "a", "button", "small", "li"]) {
    const el = document.querySelector(sel);
    if (!el) continue;
    const cs = getComputedStyle(el);
    type[sel] = { family: cs.fontFamily, size: cs.fontSize, weight: cs.fontWeight, lineHeight: cs.lineHeight, letterSpacing: cs.letterSpacing, color: cs.color };
  }

  return {
    url: location.href,
    viewport: { width: innerWidth, height: innerHeight, dpr: devicePixelRatio },
    rootVars, type,
    colors: top(colors, 12), backgrounds: top(backgrounds, 12), radii: top(radii, 8), shadows: top(shadows, 8), gaps: top(gaps, 10), paddings: top(pads, 10),
    mediaWidths: [...widths].sort(),
    keyframes,
    animated: animated.slice(0, 60),
    animatedTotal: animated.length,
    blockedSheets,
  };
}
