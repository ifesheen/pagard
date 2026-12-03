Pagard is a weekly guide to art, design, music, theatre and workshop events in Tehran. It is informational only: no tickets, no accounts. These rules say how to build screens for it. The style is **Minimal Swiss / Modern**: white, light, one blue accent, one coral dot, structure from lines rather than boxes. It is friendly in its words, not in its decoration.

## Principles

1. **Say what you know and what you do not.** Every unconfirmed fact has a label; a source link sits under each event. Never invent a time, price, venue or photo.
2. **Structure by line, not by box.** Group with the 1px `rule` above a section and `sep` hairlines between rows. No card fills, no shadows on content.
3. **One accent.** `tint` is the only colour that asks for action. `coral` is a dot that means "open now" or "new". Tones are for categories only.
4. **Persian first.** Right-to-left, Persian numerals, Jalali dates, Tehran time. English mirrors it.
5. **Fast and light.** No account, no required install, answer in one glance; fonts and images ship with the app.
6. **Friendly, plain, short.** Write the way a person at a gallery desk would speak.

## Content fundamentals

- Address the reader directly, in short sentences. "امروز تعطیل" not "متأسفانه این گالری امروز پذیرای شما نیست".
- Buttons are verbs: ذخیره، یادآوری کن، به تقویم. Toasts are past tense: ذخیره شد، کپی شد.
- Empty states invite: "اگر رویدادی می‌شناسید، ثبتش کنید." Errors name the fix: "فهرست باز نشد. اتصال را بررسی کنید و دوباره امتحان کنید."
- Counts are concrete: "۱۸ مورد الان باز است". No exclamation marks, no emoji, no marketing words.
- When the app wrote a sentence itself, it says so: "این جمله را پاگرد از روی اطلاعات منبع نوشته است."
- Persian digits through the `D()` helper; dates through the Jalali helpers; half-space (ZWNJ) in compound words; never letter-space Persian.

## Visual foundations

**Colour.** Tokens are semantic and defined for two themes, Day (`light`) and Night (`dark`). Use only tokens; no hex in components.
- Text: `label` on `bg`, `card` and `fill`; `label-2` for secondary text. `label-3` is decoration only (chevrons, grabber) because it fails 4.5:1.
- Action: `tint` for links, active tab underline and primary fill; text on it is `on-tint` (white in Day, ink in Night, because the Night blue is light).
- Signal: `coral` is a mark, never a text colour; text on a coral fill is `on-coral`. White on coral is 2.8:1 and is forbidden.
- Categories: the four tone pairs `tone-{blue,coral,amber,green}-{bg,fg}`; each passes 4.5:1 in both themes.
- Media: `on-media` over `media-scrim` for labels on photos.
- Night is `#0B0B0F` with the same lines in `#F4F4F9`; it is a theme of the same system, not a separate design.

**Type.** Estedad only (variable weight, SIL OFL 1.1, bundled; no external font host). Titles 34, 28, 24, 20 at weight 800; text 17, 15 at 400; labels 13 and 12 at 600; 11 only for numerals in badges and pins. Body line-height 1.6. Weights are 400, 600, 800 and nothing else.

**Spacing and layout.** The scale is `space-2` to `space-48` (fourteen steps). Page gutter is at least `space-16`, plus the safe-area inset. Content is one column, max 600px, centred on wide screens. Sections are 20 to 32px apart.

**Shape.** Controls use `r-ctrl` (10px); photos, hero covers, maps, callouts and sheet tops use `r-card` (14px); thumbnails `r-md`; tags `r-xs`. `r-pill` is for dots, badges, the switch and the grabber, never for buttons.

**Elevation.** There is none for content. The only shadows are on sheets, toasts and the switch knob. Depth in Night comes from `card` vs `bg`, not shadow.

**Imagery.** Priority order: the place's or event's own photo (credited and linked); a labelled sample or neighbourhood photo; a crop of the real map; an Experience Tile. Never a made-up photo or poster. Photo rights stay with their owners; ask before public release.

**Touch.** Every control is 44px or has a 44px hit area (`tap`). Pressed feedback is visible within 150ms.

## Motion

Motion explains change; it never decorates. Durations: 150ms for colour and opacity, 350 to 450ms for spring moves (button press, switch, sheet), 600ms for reveals (rule draw, theme change), about 2.3s for the launch splash. Springs use `cubic-bezier(.34,1.4,.5,1)`, ease-out uses `cubic-bezier(.2,.8,.2,1)`. Animate only `transform` and `opacity`. The launch splash is the Liquid sequence: a drop falls, blue liquid fills the screen, the word rises, the coral drop becomes the last step; a tap skips it. Day and Night switch with a circular reveal from the button. Under `prefers-reduced-motion` everything is instant or an opacity fade.

## Iconography

Inline SVG, outline only, class `ico`, stroke `icon-stroke` (1.8px, non-scaling), round caps and joins, `currentColor`. Sizes: 20px in controls, 28px in the tab bar. Icon-only controls always have an `aria-label`. No emoji, no filled icons at the same level as outline ones. The mark (three dots) is the only illustration; the coral dot is always the top step.

## Accessibility standards

- Contrast: text 4.5:1 (3:1 at 24px+), meaningful marks 3:1, in Day and Night. Audited with an automated census over all routes at 375 and 402px.
- Targets 44px; no horizontal page scroll from 375px.
- Focus: 2px `tint` ring, offset 2px; never removed. Focus moves to the main area after navigation; the document title follows the page; a skip link exists; dialogs are `inert` behind and close on Escape.
- Colour never carries meaning alone (tags have words; open-now has the word and the dot).
- Language and direction are set on the root (`lang`, `dir`); brand names stay in their script.
- Reduced motion honoured everywhere.

## Theming and platforms

Theme is chosen by the person (header button, stored) or follows the phone. Tokens switch through `[data-theme="dark"]`; the page and the `theme-color` meta follow. The same code runs as an installable web app and inside an iOS web view; nothing depends on hover, and hover styles live only inside `@media (hover: hover)`.

## Governance

- **Source of truth:** `app/styles.css` for the app; this system mirrors it. Change the CSS, then regenerate `design-system/tokens.json`.
- **Adding a token:** it needs a name from the existing stems, a value for both themes, a usage note naming the grounds it reads on, and a contrast check. A value used in one place is not a token.
- **Adding a component:** first check that Row, Chip, Tag, Button or Sheet cannot do it. A component needs a preview, a guide, all states, and a keyboard and screen-reader story.
- **Review checklist before shipping UI:** tokens only; both themes and both languages; 375px; 44px targets; 4.5:1; focus visible; reduced motion; images sized and credited; service-worker version bumped.
- **Versioning:** tokens carry a `version`; breaking changes (renaming or removing a token) bump it and are logged in the project handoff file.

## Components

Button, IconButton, Chip, Tabs, Tag, SectionHead, Row, FeatureCard, TabBar, Sheet, Switch, ExperienceTile, EmptyState, Toast, SearchField. Each guide lists what the consumer provides, the states, and the do and do-not rules.
