# Pagard (پاگرد): handoff for any AI assistant

Read this file first. It is self-contained: it tells you what the product is, what has been built, how to run and verify it, which rules the owner set, and what is still open. Everything below was checked against the repository on 2026-11-04 unless marked "unverified".

Last updated: 2026-11-23. Sections 14 to 17 at the end cover everything done after 4 Nov (data refresh, day/night, map fix, Figma, motion videos). Where an older section disagrees with sections 14+, sections 14+ win.

---

## 1. Who you are working for

- The owner is a **Persian-speaking designer**. They treat the assistant as an "app company": idea, research, product, brand, UI.
- **Reply to the owner in Persian.** Code, comments and commit messages may be English; user-facing app copy is Persian first, English second.
- This is a real product and a portfolio piece. Honesty matters more than polish: no invented data, no unverifiable claims.

## 2. The product in one paragraph

**Pagard (پاگرد)** is a weekly guide to art, design, music, theatre and "new experience" (workshop) events in Tehran. "Pagard" is the landing between two flights of stairs, where you pause. It is **informational only**: no ticketing, no event submission, no accounts. It is a static PWA, iPhone first, Persian (RTL) primary with an English toggle. A native iOS wrapper (simulator only) hosts the same web app.

Data in `app/data/app-data.json` (re-generated 2026-11-17; the first export on 2026-11-02 had 373 events and 117 places): 424 events, 122 places, 5 domains (`experience`, `design`, `visual_art`, `music`, `theater`), 13 opportunities (calls and competitions), 8 news items, 8 festivals, 4 experience organisers, 210 source URLs.

## 3. Hard rules from the owner (never break these)

1. **Never email or message anyone on the owner's behalf** (explicit: «نه به کسی ایمیل نده»). `outreach/partnership-proposals.md` is a draft for the owner only.
2. **Never sign in, create accounts, or enter passwords.**
3. **Instagram** is read only through the owner's own logged-in Chrome (Claude in Chrome extension). No likes, follows, comments or DMs. **Never open story highlights** (it would show the owner's account as a viewer). The built-in browser cannot log in to Instagram.
4. **No invented data.** Every event time, price, venue or claim must come from a source page or post. If a post does not state it, leave it empty. Events must be verified on real sites.
5. **Photos**: only openly licensed images (Wikimedia Commons, with credit) or ones the owner has permission for. The published app artifact carries Gallery Info posters, so **permission from Gallery Info and the galleries is still open** before any wide public release.
6. **Do not edit the case study or the slides unless the owner asks.** They are delivered (section 9).
7. **Do not re-propose rejected directions**: the splash styles clay, bauhaus, memphis and synthwave (owner chose Liquid).
8. **Wireframes contain no text** (grey pills, image and avatar placeholders, generic placeholder boxes for tab icons), like the reference the owner supplied.
9. **One design system everywhere**: colours, fonts, icons, buttons, sizes, spacing, weights all come from the tokens in section 7.
10. Ask before irreversible or outward-facing actions (publishing, sharing, deleting).

## 4. Current state

### Done and verified in this session
- Web app complete across 5 bottom tabs: **این هفته** (this week), **مکان‌ها** (places, with a neighbourhood map and walking routes), **مسابقات** (calls and competitions), **اخبار** (news, recap, festivals, digest), **برای شما** (reminders, followed topics, saves).
- Home segmented tabs, in order: هنرهای تجسمی, دیزاین, موسیقی, تئاتر, تجربه جدید, همه. The design tab currently shows only Tehran Design Week as "به زودی" with its site.
- **Unified design system** in `app/styles.css` (tokens, one icon style, four tone colours). Machine-readable copy: `design-system/tokens.json` (generated from the CSS; the CSS is the source of truth).
- **Liquid splash** (approved by the owner) in both `app/index.html` and `app/artifact.html`; native launch colour matches the page background.
- **Native iOS wrapper** (`ios/`) builds and runs on the iPhone 17 Pro simulator.
- **Design audit** on 2026-11-03/04 using the `web-design-guidelines` rules and the `extract-design-system` tool (details in section 8).
- **Low-fi wireframe** (36 boards, no text), **brand kit deck** (32 slides), **splash style preview** (5 styles) all published as private artifacts.

### Not done or not verified
- No test with VoiceOver, Dynamic Type or a physical iPhone. Only the browser (402x874) and the simulator were used.
- Segmented controls are 40 px tall (everything else is at least 44 px). Intentional; revisit if the owner wants strict 44.
- The brand-kit deck was **not opened after publishing** (the Slides artifact type says not to verify unasked). RTL, weights and layout there are unchecked by eye.
- `extract-design-system` sees one page in light mode only; dark mode was checked by the in-browser census and screenshots, not by that tool.
- iOS app is simulator only: bundle id `com.pagard.app` is a placeholder, no signing, no TestFlight.
- Experience data is thin because Instagram is hard to read (see section 5).
- Open business decisions: name and domain (pagard.ir and pagard.app look registered), trademark and social handles unchecked, custom logotype (currently Estedad ExtraBold), audience validation (the three audience groups in the deck are a labelled hypothesis), photo permissions, print minimum logo size (80 px is a suggestion, untested).

## 5. Data pipeline (briefly)

- Raw extractions and hand-checked data live in `data/seed/`. `agent/` normalises, de-duplicates, scores and exports to `app/data/app-data.json`.
- Sources: media weekly programmes (ISNA/Asr Iran, IMNA, Tehran Times), official sites, Tiwall, Gallery Info (used only to corroborate, not copied), and Instagram posts for experiences. darz.art is a direct competitor; do not copy from it.
- Experiences: `data/seed/handchecked_experiences.json` (source_url is the post; organiser is the page; tapping a card opens the post) and `data/seed/experience_pages.json`. Sources so far: ekeepa_art weekly programme (140 titles by weekday, no times, prices or venue), nabat_studio_ (12 workshops with dates, times, prices), ravaartstudio (4 workshops). Skipped: taha.traveler (undated), __ceramos__ (Isfahan). majarano_studio's 7-8 Aban workshops had passed; re-check weekly.
- Each week: re-read the organisers' newest "this week" posts (hashtags #تجربه_جدید and #ورکشاپ_هنری surface new organisers), then run:

```bash
python3 agent/run.py normalize data/seed/extracted_*.json --out data/seed/events.json
python3 agent/export_app.py
```

- `PHASE1-REPORT.md` explains the early findings (current Tehran design events are almost absent from the open web) and the owner's decision to keep design as the first tab. The owner also mentioned a first-edition "industrial design annual" this year that research could not find: ask them for its name or link.

## 6. Repository map (`tehran-design-app/`)

| Path | What it is |
|---|---|
| `app/` | The app. Vanilla HTML, CSS, ES modules. No framework, no build step. |
| `app/index.html` | Shell + splash markup + splash timing script |
| `app/artifact.html` | Same app for the hosted artifact (sets `window.PAGARD_EMBED`: no service worker, no downloads, hash not used for routing) |
| `app/styles.css` | All styling and all design tokens |
| `app/js/app.js` | Views, routing (hash `#/…`), state, events. ~1500 lines |
| `app/js/i18n.js` | Persian and English strings, months, weekdays, digits |
| `app/js/jalali.js` | Jalali calendar and Tehran clock |
| `app/sw.js` | Network-first service worker. `VERSION = "pagard-v42"`. **Bump it after any shipped change.** Skipped in native and embed mode |
| `app/data/app-data.json` | The data the app reads |
| `app/fonts`, `app/icons`, `app/media` | Estedad (SIL OFL 1.1), logos and icons, map and photos |
| `agent/`, `data/`, `db/`, `tests/` | Pipeline, seed data, PostgreSQL schema (unused until a backend is needed), tests |
| `brand/` | Logo SVGs and `BRAND.md` (identity guide) |
| `design-system/tokens.json` | Tokens extracted from the CSS |
| `ios/` | XcodeGen project: SwiftUI `@main` hosting a UIKit WKWebView; serves the bundled `app/` over `pagard://app/…` and sets `window.PAGARD_NATIVE` |
| `case-study/` | Interactive case study source (`template.html`, `build.py`) and `CASE-STUDY.md` |
| `outreach/` | Draft partnership proposals (do not send) |
| `handoff/sources/` | Sources of the wireframe, brand-kit deck and splash preview (section 9) |

## 7. Design system (use these; do not add raw values)

**Identity**: wordmark "پاگرد" (and "Pagard"), mark = three dots climbing like stairs, the last one coral. Light and dark logo variants in `app/icons/` and `brand/`.

**Colour** (`:root` in `app/styles.css`, with light and dark values; dark is redefined under `prefers-color-scheme: dark` and `[data-theme="dark"]`):
- Tint (brand blue) `#3452FF`, dark `#7088FF`. Coral `#FF6A4D`, dark `#FF7E66`: coral means "open now" or a new item.
- Text on coral is **ink** `--on-coral: #0B0B0F`. White on coral is only 2.8:1 and fails.
- Surfaces: `--bg` `#F2F2F7` (dark `#000`), `--card`, `--fill`, `--sep`, `--bar`. Text: `--label`, `--label-2` (secondary, safe for text), `--label-3` (decoration only, not for text).
- Four tone pairs for categories and tiles: `--tone-{blue,coral,amber,green}-{bg,fg}`. News kinds and map pins use these; the "آنچه گذشت" (recap) and "آرشیو" (archive) kinds are neutral.
- Media overlays: `--on-media`, `--media-scrim`, `--media-glass`, `--ink`.

**Type**: Estedad only (variable weight). Sizes `--fs-2xs..4xl` = 11, 12, 13, 15, 17, 20, 24, 28, 34. Weights `--fw-regular/semibold/bold` = 400, 600, 800. Persian line-height 1.6 (English 1.45).

**Space and shape**: `--space-2..48` (2, 4, 6, 8, 10, 12, 14, 16, 20, 24, 28, 32, 40, 48). Radii `--r-xs/sm/md/pill` = 8, 12, 16, 999, plus `--r-group` 22 and `--r-card` 28. `--tap: 44px` minimum touch target.

**Icons**: inline SVG with class `ico` (round caps and joins, non-scaling stroke `--icon-stroke: 1.8px`). Experience tiles use the `EXP_ART` drawings in `app.js` (48-unit grid, filled shapes at 0.2 opacity plus strokes) on one of the four tones.

**Style: Minimal Swiss / Modern** (owner's choice, 2026-11-07, for the app and the brand kit). White page, ink text, one blue accent and one coral dot. Structure comes from a 1 px ink rule above every section and 1 px hairlines between rows, not from boxes, shadows or fills. Rows are flush with the page gutter (no rounded grouped cards). Large heavy titles (34/800). Underlined text tabs instead of a pill segmented control. Outlined chips and buttons (radius 10), image corners 14, flat tone tiles without discs. Press and hover feedback is opacity, not scale. Solid white tab bar with a hairline. Dark mode is `#0B0B0F` with the same rules in `#F4F4F9`. Keep it light and warm: the owner rejected an earlier grey/black Swiss attempt (2026-10-24) as depressing.

**Rules for new UI**
- Use tokens for every size, weight, radius, space and colour. No hex literals in components.
- Small controls keep their drawn size but get a 44 px hit area (`::after` with negative inset).
- Hover styles only inside `@media (hover: hover)`. Honour `prefers-reduced-motion` for any animation.
- Animate `transform` and `opacity`; no `transition: all`.
- Persian digits via the `D()` helper; dates via the Jalali helpers; no `Intl` date formatting.
- Never use `label-3` for text. Never put white on coral.

**Accessibility behaviour already implemented**: focus moves to `#main` after each navigation and `document.title` follows the page; skip link; filter and domain sheets are `role="dialog"` with `aria-labelledby`, make the page behind `inert`, close on Escape and return focus; toasts use `role="status"`; tab bar label is localised; every route has an `h1`; images have width and height; a load failure shows a retry state instead of a blank screen.

## 8. How to run, build and verify

```bash
# Web (from tehran-design-app/)
python3 -m http.server 8765 --directory app
# open http://localhost:8765/?nosplash        (skip the splash)
#      http://localhost:8765/?splashhold      (keep the splash for review)
#      http://localhost:8765/?now=2026-11-03T09:00:00Z   (pin the demo clock)

# Tests
python3 -m unittest discover -s tests
node tests/jalali.test.mjs
```

```bash
# iOS (from tehran-design-app/ios/). Needs Xcode and XcodeGen.
xcodegen generate
xcodebuild -project Pagard.xcodeproj -scheme Pagard \
  -destination 'platform=iOS Simulator,id=F89A69A3-C611-4C93-9211-D704DF553D81' \
  -derivedDataPath build CODE_SIGNING_ALLOWED=NO build
xcrun simctl boot F89A69A3-C611-4C93-9211-D704DF553D81   # if it is shut down
xcrun simctl install F89A69A3-C611-4C93-9211-D704DF553D81 "$(find build -name Pagard.app -path '*iphonesimulator*' | head -1)"
SIMCTL_CHILD_PAGARD_NOW=2026-11-03T09:00:00Z xcrun simctl launch F89A69A3-C611-4C93-9211-D704DF553D81 com.pagard.app
```

The simulator is "iPhone 17 Pro", iOS 27.0. Web changes in `app/` are picked up on rebuild.

**Audit method used on 2026-11-03/04** (repeat after any UI change):
1. Run `npx extract-design-system "http://localhost:8765/?nosplash" --extract-only` from a scratch folder (downloads Playwright Chromium once, about 99 MB). It reads one page in light mode: check fonts, palette, radius and spacing against section 7. Do not run its `init` step in the project: it would overwrite `design-system/tokens.json` with a thinner file.
2. In a 402x874 browser, loop over the routes (`#/`, `#/galleries`, `#/calls`, `#/news`, `#/foryou`, `#/event/<id>`, `#/map`, `#/about`) and collect computed font sizes, weights, radii, paddings, tap-target sizes and images without dimensions. Everything off the scale must be zero.
3. Review `app/styles.css` and `app/js/app.js` against the Vercel Web Interface Guidelines (`https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md`).
4. Check dark mode (emulate `prefers-color-scheme: dark`), the console for errors, and the iOS simulator.

## 9. Delivered artifacts (claude.ai, private unless the owner shared them)

| What | Link |
|---|---|
| App (pilot; owner set "Anyone with the link") | https://claude.ai/artifact/MusLdjasez2o92xUfkgyBh |
| Design system (tokens, 11 components, logos, README rules) | https://claude.ai/artifact/JMAZxQCXVMjfS4BhmUpNEs |
| Interactive case study | https://claude.ai/artifact/Wni7csexZiGw1yat7iR5qp |
| Case-study slides (16, Persian RTL) | https://claude.ai/artifact/CXRGDF92BpyT4ug8MwdMHZ |
| Low-fi wireframe (8 pages A to H, 36 boards named `<Letter><NN> · name`) | https://claude.ai/artifact/GCNLzSShWcU4rPQU7pKW7H |
| Splash style preview (5 styles) | https://claude.ai/artifact/CXmZoExQdnzwn7zaVu33hV |
| Brand kit deck for the client (32 slides) | https://claude.ai/artifact/86G1unApSZKWSwjfgcm9Am |
| Case study v2 (client-ready, single HTML page) | https://claude.ai/artifact/4QzHtKpdtwJ622gAp4ZLBi |
| Design system (Swiss, 2 themes, 15 components, brand book; source in `design-system/artifact/`) | https://claude.ai/artifact/H5ieT7t3kfD861VeTP85ft |
| One-page brand kit, 2 boards (Persian `Main.dc.html`, English `English.dc.html`), 2400x1600 each, white page, light panels, minimal text (owner asked on 2026-11-07: less crowded, no black, smaller type) | https://claude.ai/artifact/3dHufinxbPtc9ojn4fS7zJ |

These links need the owner's claude.ai account. Their sources are copied into `handoff/sources/`:
- `brand-kit-deck/project/` (`deck.json`, `slides/*.html` at 1920x1080 using a closed inline-CSS subset, RTL done by hand with `flex-direction: row-reverse`, `text-align: right` and `&#8207;`) and `brand-kit-deck/uploaded-assets/` (logo SVGs, app screenshots, splash frames, fonts; the deck references uploaded copies as `/_blob/<id>`).
- `wireframe/project/` (`canvas.json` plus board files `A01…H08` and shared components `H00_Base` (icon sprite and CSS), `H01_TabBar`, `H02_AppBar`, `H03_Chips`, `H04_Row`, `H05_SecHead`, `H06_Hero`).
- `brandkit-onepage/project/` (the two one-page boards; uploaded assets are referenced as `/_blob/<id>` from that artifact only: logos, icon, screenshots, splash frames and Estedad woff2; re-upload them if you rebuild elsewhere).
- `splash-styles-preview/` (`template.html`, `build.py`, `splash-styles.html`).
- Case study source: `case-study/template.html` and `build.py`. Re-run only when the owner asks, and keep every number tied to `app-data.json`.

Brand-kit deck content, in order: cover, contents, intro, problem, audience (labelled "فرضیه"), values, idea, logo, construction, clearspace, variants, misuse, primary colour, colour system, contrast (computed WCAG ratios), tones, typeface, type scale, type rules, UI principles, components, icons, imagery, splash motion, motion tokens, app icon, app screens, dark mode, voice, social, deliverables, closing. It was built on the **existing** identity (`brand/BRAND.md`), not a new logo.

## 10. Decision log (chronological)

- **2026-10-24**: pilot app; first Minimal Swiss attempt rejected (grey/black); (revisited 2026-11-07, see below); name Pagard and the stair-and-coral-dot logo chosen by the owner; Estedad chosen over paid fonts; informational only (event submission removed); design is always the first tab; darz.art noted as competitor.
- **2026-11-01**: tab order set; "تجربه جدید" (experiences) tab added after theatre; its sub-chips removed; grouped by weekday.
- **2026-11-02**: design system, interactive case study and slides published; native iOS wrapper on iPhone 17 Pro; low-fi wireframe v1 then v3 (no text, 36 boards, shared components).
- **2026-11-03**: tokens migrated across `styles.css`; experience tiles redrawn on four tones; splash styles previewed and **Liquid** approved and applied; brand-kit deck built; launch colour made neutral so it matches the splash start.
- **2026-11-20 (motion + theme)**: splash timeline cut to 0.55x (leave at 2.3 s); day/night toggle in the header (stored in `localStorage` key `pagard.theme`, nothing stored = follow the phone, circular reveal via View Transitions); micro-interactions: ring pulse on save/chips, self-drawing section rules, springy card press, rows slide in. `agent/fetch_tiwall_images.py` downloads each Tiwall page's og:image for events (credited to Tiwall); Tiwall timed out on 2026-11-20 so no workshop photos were fetched yet. Instagram-sourced events cannot have photos. SW v40.
- **2026-11-17 (data refresh)**: re-read Gallery Info (41 exhibitions), Tiwall (158 shows and concerts) and Tiwall workshops, rebuilt and exported: 373 to 424 events, 117 to 122 places, generated_at 2026-11-17. `agent/refresh.sh` now runs the whole chain. Fixed `export_app.py` crashing on events without a Persian title. News, contests and festivals were NOT refreshed (still from late October); Instagram experience entries are from 1 Nov and expiring.
- **2026-11-17 (design critique pass)**: automated contrast and size audit over 10 routes. Found: white text on the blue-to-coral gradient of the digest hero (coral end fails), 11 px tab labels. Fixed: flat blue band, 12 px tab labels, tighter section rhythm. No other contrast failures. SW v40.
- **2026-11-08 (friendly + practical pass)**: owner asked for an app that feels friendly, real and useful for young people, like Blu Bank, and for a client-ready case study that does not read as AI-made. Studied blubank.com with extract-design-system (Yekan Bakh, blue `#307FE2`, radii 8 to 16, pill buttons, very short copy). Took the tone and clarity, not the look. Added: quick filter chips under the home tabs (Open now, Free, Near me), a live sentence in the home subtitle ("N open now"), event actions (Save, Remind, Calendar) moved right under the title, radii softened (card 14, controls 10). Case study v2: `case-study/pagard-case-study-v2.html` (source `case-study/v2/template.html` and `build.py`), published at https://claude.ai/artifact/4QzHtKpdtwJ622gAp4ZLBi. Written in the designer's voice without naming tools; every number comes from `app-data.json` or the audit. SW v40.
- **2026-11-07 (style)**: owner asked for Minimal Swiss / Modern across the app and the brand kit. `styles.css` restyled (tokens `--rule`, `--r-ctrl`, radii 4/6/8, flat surfaces, underlined tabs); iOS app rebuilt; one-page brand kit rebuilt in the same style (white, hairline grid) with new simulator screenshots.
- **2026-11-07**: tone text colours darkened for AA on their tints (coral fg `#BD3A20`, green fg `#0A7355`; they were 3.9:1); one-page brand kit boards (Persian and English) published as a Design artifact. SW v40.
- **2026-11-03/04**: design audit (section 8): tap targets, off-scale sizes, ink on coral, tone tokens for kinds and map pins, hover, sheet focus and inert, per-route focus and title, load-error state, image dimensions, About heading; SW v31; iOS app rebuilt. The `extract-design-system` run confirmed fonts, palette, radii and sizes match the tokens.

## 11. Pitfalls learned the hard way

- **Browser caches CSS and JS modules.** Navigating to the same URL with a different hash does not reload. After edits, run `await fetch('styles.css', {cache: 'reload'})` and `fetch('js/app.js', {cache: 'reload'})`, then reload, or add a throw-away query such as `?v=35`.
- The service worker is network-first but still holds a cache; bump `VERSION` in `app/sw.js` for every shipped change.
- macOS `sed -i` needs an empty backup argument (`sed -i ''`); prefer a short Python patch.
- The dev server started by the desktop app can die between sessions (connection refused); restart it before testing or running the extractor.
- The iOS simulator can be shut down between sessions; `xcrun simctl boot` first. Simulator screenshots lag after taps; capture with `xcrun simctl io <udid> screenshot` after a short delay.
- Design-canvas boards (wireframe artifact) take about 25 s to load when viewed in Chrome.
- Scratch workspaces and `/private/tmp` scratchpads disappear when a session is deleted. Anything worth keeping must live in the project folder (this is why `handoff/sources/` exists).
- Slides RTL is manual (no automatic direction), and slide CSS is a restricted inline subset.
- Prefer `--label-2` over `--label-3` for any text; `--label-3` fails contrast.

## 12. Suggested next steps (none are authorised yet; ask the owner)

1. Open the brand-kit deck once in the owner's Chrome and check RTL, weights and overflow by eye.
2. Real accessibility test: VoiceOver on the simulator, Dynamic Type, keyboard on desktop Safari and Chrome.
3. Weekly data refresh (section 5), and a re-check of experience organisers.
4. Business items for the owner: domain and trademark check, social handles, photo permissions from Gallery Info and the galleries, an owner-approved custom logotype.
5. Signed build for a physical iPhone and TestFlight (needs an Apple developer team and a real bundle id).
6. Extend the extractor check to dark mode and to other routes if the owner wants stricter proof.

## 13. First five minutes for a new assistant

1. Read this file, then `brand/BRAND.md` and the top of `PHASE1-REPORT.md`.
2. Start the web server (section 8) and open `/?nosplash` at 402x874, light and dark.
3. Skim `app/styles.css` (tokens at the top) and the `render()` function in `app/js/app.js`.
4. Make changes with tokens only, bump `sw.js`, re-run the audit (section 8), rebuild iOS if the change should appear natively.
5. Report to the owner in Persian: what changed, what you verified, what you did not.


---

## 14. State of the app on 2026-11-23 (final)

- 5 tabs as before. **Day / Night theme** with a header toggle (key `pagard.theme`, nothing stored = follow phone, circular reveal via View Transitions), i18n keys `themeToDark`, `themeToLight`. Swiss style in both themes (Night bg `#0B0B0F`).
- **Data**: 424 events, 122 places (generated 2026-11-17). `agent/refresh.sh` runs the whole chain (scrape, normalise, export). News, contests and festivals were not refreshed after late October. Instagram experience entries date from 1 Nov and expire.
- **Real course photos**: `agent/fetch_tiwall_images.py` saves each Tiwall page's og:image to `app/media/events/tw-<id>.jpg` (credited to Tiwall). Instagram experiences cannot have photos. Photo rights stay with owners; ask before public release.
- **Map bug fixed (2026-11-21)**: Rashidi gallery (lon 51.3378) lay outside the stitched OpenStreetMap image, so its card showed beige. Fix: added one tile column on the west (`app/media/map-tehran.jpg` is now 2304x2560, `data/seed/map.json` and `app-data.json` have `tx0: 10528`, `w: 2304`), and `mapCrop()` in `app/js/app.js` now clamps the crop to the image (a `.crop-layer` with `clamp()`), with the pin placed by pixel position. SW bumped to **v42**.
- iOS wrapper in `ios/` was NOT rebuilt after the 2026-11-20/21 changes (theme, map fix). Rebuild before showing it (section 8).
- Tests: `python3 -m unittest discover -s tests`, `node tests/jalali.test.mjs`.

## 15. Figma file (built 2026-11-21/22)

File: https://www.figma.com/design/m4eVLt5V1vF9GMx3GUAsRY (owner's team, design file). Built with the Figma MCP `use_figma` tool from measured DOM data, not screenshots; every screen is editable layers.
- Page **Mobile screens**: 16 screens x Day/Night = 32 frames (402x874, the first viewport only): 01 Home, 02 Home experiences, 03 Home English, 04 Event, 05 Places, 06 Map, 07 Contests, 08 Contest detail, 09 News, 10 News article, 11 For you, 12 Festivals, 13 Digest, 14 About, 15 Place detail, 16 Filters sheet. Photos and maps are flat colour placeholders (the Plugin API cannot upload images). Frames use absolute positions, no auto layout yet, and are not yet linked to the components.
- Page **Foundations**: variable collections `Color` (27 tokens, modes Day/Night, scopes and WEB code syntax set), `Spacing` (14), `Radius` (7); 11 Estedad text styles (Title 34/28/24/20, Headline 17, Body 17/15, Label 15/13/12, Micro 11); specimen frames for colours (both modes), type, spacing and radius.
- Page **Components**: 15 component sets bound to those variables and styles: Button (12 variants), IconButton, Chip, Tab, Tag, Switch, SectionHead, Row, TabBar, SearchField, Toast, ExperienceTile, EmptyState, FeatureCard, Sheet. Night works via variable mode.
- Page **Wireframes**: all 34 low-fi boards from `handoff/sources/wireframe/` in sections A to H, built from 24 `WF/...` components (TabBar, AppBar, Chips, Row, SecHead, Hero).
- Rebuild tooling is in `tools/figma/` (DOM extractor, wireframe compiler, compiled payloads). Fonts: Figma has `Estedad-VF` installed. Lessons: set `layoutSizingHorizontal='FILL'` instead of `layoutAlign='STRETCH'` after appending; text needs `textAutoResize='WIDTH_AND_HEIGHT'` for single lines (Figma metrics are slightly wider than Chrome); `createImageAsync` is not allowed.

## 16. Motion videos (Hyperframes), what the owner wants

Sources are in `motion/`. Final: `motion/pagard-square-final-preview.mp4` (1080x1080 preview; the full 1920x1920 render lives on the owner's Desktop in `Pagard-Motion-Square/pagard-square-v3.mp4`).
- Final design (square 1920x1920, 51.2 s): light background (`#f4f5fa` with a faint blue grid), hook as two separate lines («از کافه و گالری خسته شدی؟» / «دنبال تجربه‌ی تازه‌ای؟»), a large straight iPhone frame playing a **real recording of the app** with tap ripples (Playwright at 804x1668 with `html{zoom:2}`, CDP screencast, sped 1.15x), 11 side caption cards (number, title, subtitle) left and right, notch safe zone (status strip above the video that turns dark with the theme), finale = the app's own Liquid splash full screen. Music: synthesized warm track (Rhodes chords, marimba, soft groove), `motion/assets/music4.m4a`, made by `tools/music/synth.py`.
- Owner feedback to keep honouring: all text Persian, Estedad only (no mono or other fonts), whole lines not word-split, no tilted/rotated phone screens, no floating chips over text, little empty space, text small relative to the screen, one sentence per line, continuous music with no cuts, ends with the app's real splash scaled to full frame, no stats scene, light background (the owner disliked colourful gradient blobs).
- Hyperframes facts: `npx hyperframes check --json` must show ok; render with `npx hyperframes render --output x.mp4`; the renderer **ignores CSS/GSAP transforms on `<video>`** and a video nested in a timed scene fails lint; for zooming footage, extract frames to images and step through them. ffmpeg here has no libx264 or mp3: use `h264_videotoolbox` and `aac`.
- Older motion folders on the Desktop (`Pagard-Motion`, `Pagard-Motion-Full`, `Pagard-Motion-Neo`) are superseded; they contain earlier rejected cuts.

## 17. Open items (final)

1. Rebuild the iOS app with the current `app/` and re-test.
2. Photo permissions (Gallery Info, Tiwall) before any public release.
3. Refresh news, contests, festivals and experience data; re-check organisers.
4. The case study (`case-study/pagard-case-study-v2.html`) and slides quote the 2026-11-02 numbers (373 events, 117 places); the app now has 424 and 122. The owner said not to edit them unless asked: ask first.
5. Figma: link screens to components, add auto layout, upload real photos, build long scrolling versions.
6. Business items from section 4 (domain, trademark, logotype, audience validation).

## 18. Final round, 2026-11-30 to 12-01 (case study v3, iOS iPhone 17, intro motion)

- **Data refreshed** 2026-11-29 (`agent/refresh.sh` + `fetch_tiwall_images.py` + `fetch_event_images.py`): 433 events, 118 places, 245 sources, 219 events with their own page image. Tehran Design Week 1405 checked on tehrandesignw.com on 30 Nov: exhibition 6-9 Bahman at Iran Mall, city programme 6-12 Bahman; updated in `data/seed/festivals.json`, `news.json`, `watchlist.json` (status `confirmed`).
- **Heuristic review** of 18 screens Day/Night (automated overflow/clipped/broken-image/touch checks + manual look). 8 fixes: place counts say «رویداد» not «نمایشگاه»; broken images fall back to a tile; news without a photo get a typographic cover (kind + date); off switch gets a 1 px `label-2` border (was 1.1:1); design tab empty state = honest statement + Design Week + open design competitions; zero counts hidden (`cnt()`); long month names fit the 64 px badge; watchlist shows «تاریخ قطعی» when confirmed. SW now **v46**.
- **Tokens**: `design-system/build_tokens.py` writes `pagard.tokens.json` (three layers: 68 primitive, 70 semantic Day/Night, 103 component for 21 components) and `tokens.json`; CSS generated as `pagard.tokens.css`; specs in `COMPONENTS.md`. Hex outside token blocks 10 -> 0, raw px 139 -> 113 (new tokens `--brand-blue`, `--paper`, `--map-paper`, `--icon-xs..xl`, `--thumb`, `--ctrl-h`).
- **iOS** (`ios/`): built for **iPhone 17** (iOS 27 sim). Page colours as launch/background (white / #0B0B0F), status bar follows the in-app theme (JS `native("theme")` -> `overrideUserInterfaceStyle`), haptics on tab/save/theme, edge-swipe back, no link previews.
- **Case study v3** (`case-study/v3/`): `build.py` -> `pagard-case-study-fa.html` / `-en.html`, 32 boards 1600x1000 each, Behance structure; PDFs `Pagard-CaseStudy-FA.pdf`, `-EN.pdf`; PNG boards in `boards-fa/`, `boards-en/`. Owner chose: no invented research. Interviews, survey and usability test appear as a **plan**; persona is labelled proto-persona; the v1 logo is labelled as redrawn. Screens from `shots/` (UI, wireframe mode, grid overlay), components from `comps/` (captured from the live app). Render: Playwright script (see bundle `tools/`).
- **Intro motion** (`motion-intro/`): vertical 1080x1920, 31.6 s, Telegram-feature style (phone centred, real screenshots scrolled/pushed inside, tap ripples, one-line captions, night circular reveal), ends on the real splash recorded at 1080x1920. Music `assets/music5.m4a` from `tools/synth5.py` (116 BPM, Karplus-Strong santur-like pluck, D Esfahan colour). Output `pagard-intro.mp4`.
- **Figma**: owner said not to build in Figma this round. Not done.

## 19. Short interactive case study site, promo video, mockups (2026-12-01)

- **Site** `web/`: `pagard-story.html` is the source (published as an Artifact), `build.sh` writes the standalone `index.html` (use it on any static host or open locally). Assets in `web/img/`. Persian, RTL, app style (white/ink/blue/coral, 1 px rules), Day/Night. Micro-interactions with Motion 11.11.13 (UMD from jsDelivr) and CSS: theme circular reveal, sliding nav/tab underlines, scroll progress, hopping logo dots, phone tilt, counters, process accordion, wireframe/UI slider, logo and colour pickers, font weight slider, chips/switch/save playground, flip cards for the 8 fixes. Tested with Playwright at 1280 and 390 px: no horizontal overflow, no broken images, no console errors.
- **Published**: https://claude.ai/artifact/7X5m5eo4m8ktEhsSaqUhbM (private until the owner switches sharing to public from the Share menu).
- **Promo video** `promo/pagard-promo.mp4` (1920x1080, 20 s, Hyperframes, made with the brag + persian-motion-director rules: one camera travelling right to left, word-level reveals, 120 BPM bar grid). Music `promo/tools/synth6.py`. Plan in `promo/brag-plan.md`.
- **Mockups** `promo/mockups/*.png` (2400x1600), script `promo/mockups.mjs` (argument: folder that has `node_modules/playwright`).
- Writing rules used for Persian: formal-but-plain on the site, whole words only in motion, no letter-spacing, half-spaces and Persian digits.
- Open: photo permissions before wide public sharing (event posters belong to their owners); user research not done; Figma not updated this round (owner paused it).

## 20. Designer research and corrections (2026-12-01)

- Owner asked for research done by the designer, and **states photo permission is granted** (2026-12-01).
- **No participants.** Secondary data: national cultural consumption survey 1398 (via Donya-e-Eqtesad): 87.2% never go to theatre; of cinema/theatre goers 59.7% with family, 37% friends, 3.3% alone. ISPA June 2026 (unofficial translation, ispa-2026.netlify.app): Instagram 64.4%, Telegram 48.5% of internet users. Scripted cognitive walkthrough of 6 tasks (`tools/capture/walk.mjs`). Never present these as interviews or a user test.
- **Corrections**: 433 is the number of records; only **232 were live** on 30 Nov, and all 156 Instagram experiences had ended. Competitor table fixed: Gallery Info has open calls (also a today list and nearby galleries). Older docs saying "433 live" are wrong.
- App: search also matches organiser, empty search shows next steps, placeholder says events, active reminder label shortened, buttons do not wrap; SW v47.

- 2026-12-01: public app artifact https://claude.ai/artifact/MusLdjasez2o92xUfkgyBh updated to the final version (SW v47 code, data of 29-30 Nov) with the owner's approval.
