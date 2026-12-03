An outlined square for header and detail-bar actions: search, filters, theme, share, save, remind.

**The consumer provides** an inline SVG with class `ico` and an `aria-label` (icon-only buttons have no text). Toggles also set `aria-pressed`.

- Drawn 36px, hit area 44px through `::after` (inset -5px). Border `sep`, icon `tint`, radius `r-ctrl`.
- On: `tint` fill with `on-tint` icon. Count badges use `coral` with `on-coral` text.
- Icons are outline only, stroke `icon-stroke`, round caps and joins.