"""Build the three-layer Pagard token file from app/styles.css (the source of truth).

  python3 design-system/build_tokens.py

Writes design-system/pagard.tokens.json  (primitive -> semantic Day/Night -> component, W3C-style $value/$type)
       design-system/tokens.json         (flat Day/Night map, kept for older tools)
Then:  node <design-system skill>/scripts/generate-tokens.cjs --config design-system/pagard.tokens.json -o design-system/pagard.tokens.css
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = open(os.path.join(HERE, "..", "app", "styles.css"), encoding="utf-8").read()


def block(selector_regex):
    m = re.search(selector_regex + r"\s*\{(.*?)\n\s*\}", CSS, re.S)
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", m.group(1))) if m else {}


root = {}
for m in re.finditer(r"(?m)^:root \{(.*?)^\}", CSS, re.S):
    root.update(dict(re.findall(r"--([\w-]+):\s*([^;]+);", m.group(1))))
dark = block(r':root\[data-theme="dark"\]')
dark_tones = {}
for m in re.finditer(r':root\[data-theme="dark"\] \{(.*?)\}', CSS, re.S):
    dark_tones.update(dict(re.findall(r"--([\w-]+):\s*([^;]+);", m.group(1))))

C = lambda v: {"$value": v.strip(), "$type": "color"}
Dm = lambda v: {"$value": v.strip(), "$type": "dimension"}
ref = lambda path: {"$value": "{" + path + "}"}

# ---------- 1. primitive: raw values, named by what they are ----------
primitive = {
    "color": {
        "blue": {"500": C("#3452FF"), "300": C("#7088FF")},
        "coral": {"500": C("#FF6A4D"), "400": C("#FF7E66"), "700": C("#BD3A20")},
        "amber": {"700": C("#B84E00"), "300": C("#FFB340")},
        "green": {"700": C("#0A7355"), "400": C("#34C759")},
        "ink": {"950": C("#0B0B0F"), "900": C("#15161C"), "800": C("#2A2C3A"), "600": C("#575A70"), "400": C("#9A9DB0"),
                "200": C("#E4E5EC"), "100": C("#F3F4F8"), "50": C("#F4F4F9"), "0": C("#FFFFFF")},
        "map": {"paper": C(root.get("map-paper", "#E9E5DC")), "ink": C(root.get("map-ink", "#333333"))},
    },
    "space": {k.replace("space-", ""): Dm(v) for k, v in root.items() if k.startswith("space-")},
    "fontSize": {k.replace("fs-", ""): Dm(v) for k, v in root.items() if k.startswith("fs-")},
    "fontWeight": {k.replace("fw-", ""): {"$value": int(v), "$type": "fontWeight"} for k, v in root.items() if k.startswith("fw-")},
    "radius": {k.replace("r-", ""): Dm(v) for k, v in root.items() if k.startswith("r-") and k != "r-group"},
    "size": {k: Dm(v) for k, v in root.items() if k.startswith(("icon-", "thumb", "ctrl-h", "tap", "hairline")) and k != "icon-stroke"},
    "stroke": {"icon": Dm(root.get("icon-stroke", "1.8px"))},
    "font": {"family": {"$value": "Estedad, -apple-system, 'SF Pro Text', system-ui, sans-serif", "$type": "fontFamily"}},
    "motion": {"spring": {"$value": root.get("spring", ""), "$type": "cubicBezier"}, "ease": {"$value": root.get("ease", ""), "$type": "cubicBezier"},
               "fast": {"$value": "160ms", "$type": "duration"}, "base": {"$value": "250ms", "$type": "duration"}, "slow": {"$value": "350ms", "$type": "duration"}},
}

# ---------- 2. semantic: purpose, in two themes ----------
ROLES = ["bg", "card", "fill", "label", "label-2", "label-3", "sep", "rule", "tint", "tint-soft", "on-tint", "coral", "on-coral",
         "warn", "warn-soft", "on-media", "media-scrim", "media-glass", "bar"]
TONES = [f"tone-{t}-{p}" for t in ("blue", "coral", "amber", "green") for p in ("bg", "fg")]
day = {r: C(root[r]) for r in ROLES if r in root}
day.update({t: C(root[t]) for t in TONES if t in root})
night = {r: C(dark.get(r, root.get(r))) for r in ROLES if r in root}
night.update({t: C(dark_tones.get(t, root.get(t))) for t in TONES if t in root})
semantic = {"color": {"day": day, "night": night},
            "text": {"title-1": {"$value": {"size": "{primitive.fontSize.4xl}", "weight": 800, "lineHeight": 1.25}, "$type": "typography"},
                     "title-2": {"$value": {"size": "{primitive.fontSize.3xl}", "weight": 800, "lineHeight": 1.3}, "$type": "typography"},
                     "title-3": {"$value": {"size": "{primitive.fontSize.2xl}", "weight": 800, "lineHeight": 1.35}, "$type": "typography"},
                     "headline": {"$value": {"size": "{primitive.fontSize.lg}", "weight": 800, "lineHeight": 1.5}, "$type": "typography"},
                     "body": {"$value": {"size": "{primitive.fontSize.lg}", "weight": 400, "lineHeight": 1.6}, "$type": "typography"},
                     "callout": {"$value": {"size": "{primitive.fontSize.md}", "weight": 400, "lineHeight": 1.6}, "$type": "typography"},
                     "label": {"$value": {"size": "{primitive.fontSize.sm}", "weight": 600, "lineHeight": 1.4}, "$type": "typography"},
                     "caption": {"$value": {"size": "{primitive.fontSize.xs}", "weight": 600, "lineHeight": 1.4}, "$type": "typography"},
                     "micro": {"$value": {"size": "{primitive.fontSize.2xs}", "weight": 600, "lineHeight": 1.2}, "$type": "typography"}},
            "layout": {"gutter": ref("primitive.space.16"), "section-gap": ref("primitive.space.32"), "row-gap": ref("primitive.space.14"),
                       "max-width": Dm("600px"), "columns": {"$value": 4, "$type": "number"}, "column-gap": ref("primitive.space.16"), "baseline": ref("primitive.space.8")}}

# ---------- 3. component: one token per decision a component makes ----------
S = "semantic.color.{theme}."
component = {
    "button": {"height": ref("primitive.size.ctrl-h"), "radius": ref("primitive.radius.ctrl"), "padding-x": ref("primitive.space.20"), "font": ref("semantic.text.headline"),
               "primary-bg": ref(S + "tint"), "primary-fg": ref(S + "on-tint"), "tinted-bg": ref(S + "tint-soft"), "tinted-fg": ref(S + "tint"),
               "outline-border": ref(S + "label"), "outline-fg": ref(S + "label"), "pressed-opacity": {"$value": 0.6, "$type": "number"}, "disabled-opacity": {"$value": 0.4, "$type": "number"}},
    "icon-button": {"size": ref("primitive.size.tap"), "radius": ref("primitive.radius.ctrl"), "border": ref(S + "sep"), "icon": ref("primitive.size.icon-sm"), "fg": ref(S + "tint")},
    "chip": {"height": Dm("36px"), "radius": ref("primitive.radius.pill"), "border": ref(S + "sep"), "fg": ref(S + "label"), "selected-bg": ref(S + "fill"), "dot": ref(S + "coral")},
    "tab": {"font": ref("semantic.text.label"), "fg": ref(S + "label-2"), "active-fg": ref(S + "label"), "indicator": ref(S + "tint"), "indicator-height": Dm("2px"), "rail": ref(S + "sep")},
    "tag": {"radius": ref("primitive.radius.ctrl"), "font": ref("semantic.text.caption"), "bg": ref(S + "fill"), "fg": ref(S + "label-2"),
            "good-bg": ref(S + "tone-green-bg"), "good-fg": ref(S + "tone-green-fg"), "warn-bg": ref(S + "tone-amber-bg"), "warn-fg": ref(S + "tone-amber-fg")},
    "section-head": {"rule": ref(S + "rule"), "rule-width": ref("primitive.size.hairline"), "title": ref("semantic.text.title-3"), "count": ref(S + "label-2")},
    "row": {"thumb": ref("primitive.size.thumb"), "thumb-radius": ref("primitive.radius.md"), "separator": ref(S + "sep"), "title": ref("semantic.text.headline"), "sub": ref(S + "label-2"), "chevron": ref(S + "label-3")},
    "feature-card": {"radius": ref("primitive.radius.card"), "aspect": {"$value": "3 / 2", "$type": "string"}, "status-bg": ref(S + "media-glass")},
    "tab-bar": {"bg": ref(S + "bar"), "border": ref(S + "sep"), "icon": ref("primitive.size.icon-xl"), "fg": ref(S + "label-2"), "active-fg": ref(S + "tint"), "badge": ref(S + "coral")},
    "search-field": {"height": ref("primitive.size.tap"), "radius": ref("primitive.radius.ctrl"), "bg": ref(S + "fill"), "placeholder": ref(S + "label-2")},
    "switch": {"width": Dm("51px"), "height": Dm("31px"), "off-bg": {"$value": "color-mix(in srgb, {" + S + "label} 16%, transparent)"}, "on-bg": ref(S + "tone-green-fg"), "knob": ref(S + "on-media")},
    "sheet": {"radius": ref("primitive.radius.card"), "bg": ref(S + "bg"), "grabber": ref(S + "label-3"), "scrim": ref(S + "media-scrim")},
    "toast": {"radius": ref("primitive.radius.ctrl"), "bg": ref(S + "label"), "fg": ref(S + "bg")},
    "experience-tile": {"radius": ref("primitive.radius.md"), "tones": {"$value": ["blue", "coral", "amber", "green"], "$type": "string[]"}},
    "news-cover": {"radius": ref("primitive.radius.card"), "bg": ref(S + "tint"), "fg": ref(S + "on-tint"), "recap-bg": ref(S + "label"), "date": ref("semantic.text.title-1")},
    "deadline-chip": {"soon-bg": ref(S + "tone-amber-bg"), "soon-fg": ref(S + "tone-amber-fg"), "ok-bg": ref(S + "tone-green-bg"), "ok-fg": ref(S + "tone-green-fg")},
    "month-badge": {"width": Dm("64px"), "height": ref("primitive.size.thumb"), "radius": ref("primitive.radius.md"), "bg": ref(S + "tint-soft"), "fg": ref(S + "tint")},
    "map-pin": {"size": ref("primitive.size.icon-xs"), "ring": ref("primitive.color.ink.0"), "hit-area": ref("primitive.size.tap"), "paper": ref("primitive.color.map.paper")},
    "fact-row": {"label": ref("semantic.text.caption"), "label-fg": ref(S + "label-2"), "value": ref("semantic.text.body"), "separator": ref(S + "sep")},
    "callout": {"radius": ref("primitive.radius.card"), "bg": ref(S + "tint-soft"), "icon": ref(S + "tint")},
    "app-header": {"title": ref("semantic.text.title-1"), "accent": ref(S + "tint"), "date": ref(S + "label-2"), "actions": ref("component.icon-button.size")},
}
tokens = {"$schema": "https://design-tokens.org/schema.json",
          "$description": "Pagard design tokens, three layers. Generated from app/styles.css by design-system/build_tokens.py. {theme} is day or night.",
          "primitive": primitive, "semantic": semantic, "component": component}
json.dump(tokens, open(os.path.join(HERE, "pagard.tokens.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
flat = {"$description": "Flat Pagard tokens (Day/Night). See pagard.tokens.json for the three-layer version.",
        "color": {"light": {k: v["$value"] for k, v in day.items()}, "dark": {k: v["$value"] for k, v in night.items()}},
        "space": {k: v["$value"] for k, v in primitive["space"].items()}, "fontSize": {k: v["$value"] for k, v in primitive["fontSize"].items()},
        "radius": {k: v["$value"] for k, v in primitive["radius"].items()}, "size": {k: v["$value"] for k, v in primitive["size"].items()}}
json.dump(flat, open(os.path.join(HERE, "tokens.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
n = lambda d: sum(n(v) if isinstance(v, dict) and "$value" not in v else 1 for v in d.values())
print("primitive", n(primitive), "semantic", n(semantic), "component", n(component), "components", len(component))
