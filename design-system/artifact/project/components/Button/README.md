A button starts an action. Variants: **primary** (`tint` fill, `on-tint` text), **default** (1px `label` outline), **tinted** (`tint-soft` fill, `tint` text), and **small** (36px high, 44px hit area).

**The consumer provides** a verb label (Save, Remind me, Add to calendar), an `onClick`, and `aria-pressed` when it toggles.

- One primary per screen. On an event page: Save is primary until saved, then tinted.
- Height 48px (small 36px), radius `r-ctrl`, horizontal padding `space-24`. Label `body-l` at weight 800 (small: 600).
- States: pressed scales to .95 on a spring; disabled is .4 opacity and not focusable; focus is a 2px `tint` ring offset 2px.
- Do not use white text on `coral`. Do not make a pill: radius is `r-ctrl`.