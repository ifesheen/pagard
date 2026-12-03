"""Build the Pagard logo (approved option A, "the dots are steps") and app icons.

The word is set in Estedad ExtraBold with a dotless beh (U+066E) standing in for پ; its
three dots are drawn as a small staircase climbing toward the reading direction, the top
step in coral. Text is shaped with HarfBuzz and turned into outlines with fontTools, so the
files do not depend on installed fonts.

  python brand/build_brand.py      (needs fonttools, uharfbuzz, pillow)
"""
import os

from PIL import Image, ImageDraw

from logo_options import CORAL, INK, shape  # shaping helpers shared with the option sheet

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(HERE, "..", "app", "icons")
FONT_LATIN = os.path.join(HERE, "fonts", "Estedad-ExtraBold-latin.ttf")
BLUE, WHITE = "#3452FF", "#FFFFFF"

# The staircase, as offsets of the dot radius from the bowl's centre-bottom (x left -, y down +).
STAIR = [(1.5, 5.4), (0, 3.8), (-1.5, 2.2)]  # last one is the top step


def wordmark_fa(ink, s=0.12, pad=8):
    d, width, boxes, upem = shape("ٮاگرد")
    bl, br, bottom, _ = boxes[0]
    cx, r = (bl + br) / 2, 0.075 * upem
    dots = "".join(
        f'<circle cx="{(cx + dx * r) * s:.1f}" cy="{(-bottom + dy * r) * s:.1f}" r="{r * s:.1f}" fill="{CORAL if i == 2 else ink}"/>'
        for i, (dx, dy) in enumerate(STAIR))
    top, low = 0.86 * upem * s, 0.5 * upem * s
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} {-top:.1f} {width * s + 2 * pad:.1f} {top + low:.1f}">'
            f'<title>پاگرد</title><path transform="scale({s})" d="{d}" fill="{ink}"/>{dots}</svg>')


def mark(dot, size=120, bg=None, rx=27):
    """The staircase of three dots on its own, used as the symbol and the app icon."""
    pts = [(80, 78), (60, 58), (40, 38)]
    back = f'<rect width="{size}" height="{size}" rx="{rx}" fill="{bg}"/>' if bg else ""
    circles = "".join(f'<circle cx="{x}" cy="{y}" r="12" fill="{CORAL if i == 2 else dot}"/>' for i, (x, y) in enumerate(pts))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}"><title>Pagard</title>{back}{circles}</svg>'


def wordmark_en(ink, s=0.12, pad=8):
    import uharfbuzz as hb
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    blob = hb.Blob.from_file_path(FONT_LATIN)
    font = hb.Font(hb.Face(blob))
    buf = hb.Buffer(); buf.add_str("Pagard"); buf.guess_segment_properties(); hb.shape(font, buf, {})
    tt = TTFont(FONT_LATIN); gs, order = tt.getGlyphSet(), tt.getGlyphOrder()
    pen = SVGPathPen(gs); x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        gs[order[info.codepoint]].draw(TransformPen(pen, (1, 0, 0, -1, x + pos.x_offset, -pos.y_offset)))
        x += pos.x_advance
    upem = tt["head"].unitsPerEm
    # Staircase mark to the left of the word, sized to the x-height.
    r = 0.075 * upem * s
    mx = [(-6 * r + i * 2.2 * r, -(0.18 + 0.2 * i) * upem * s) for i in range(3)][::-1]
    dots = "".join(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{CORAL if i == 0 else ink}"/>' for i, (cx, cy) in enumerate(mx))
    top, low = 0.8 * upem * s, 0.25 * upem * s
    left = -7.5 * r
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left - pad:.1f} {-top:.1f} {x * s - left + 2 * pad:.1f} {top + low:.1f}">'
            f'<title>Pagard</title><path transform="scale({s})" d="{pen.getCommands()}" fill="{ink}"/>{dots}</svg>')


def icon_png(size, path, inset=0.0):
    ss = 4; S = size * ss
    img = Image.new("RGB", (S, S), BLUE)
    dr = ImageDraw.Draw(img)
    k = S / 120 * (1 - inset * 2)
    off = S * inset
    for i, (x, y) in enumerate([(80, 78), (60, 58), (40, 38)]):
        r = 12 * k
        cx, cy = off + x * k, off + y * k
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CORAL if i == 2 else WHITE)
    img.resize((size, size), Image.LANCZOS).save(path)


def main():
    os.makedirs(ICONS, exist_ok=True)
    files = {
        "pagard-logo-fa.svg": wordmark_fa(INK),
        "pagard-logo-fa-light.svg": wordmark_fa(WHITE),
        "pagard-logo-en.svg": wordmark_en(INK),
        "pagard-logo-en-light.svg": wordmark_en(WHITE),
        "pagard-mark.svg": mark(BLUE),
        "pagard-mark-light.svg": mark(WHITE),
        "favicon.svg": mark(WHITE, bg=BLUE),
    }
    for name, svg in files.items():
        for folder in (HERE, ICONS):
            if folder == HERE and name == "favicon.svg":
                continue
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(svg)
    with open(os.path.join(HERE, "pagard-mark-paper.svg"), "w", encoding="utf-8") as f:
        f.write(mark(WHITE, bg=BLUE))
    icon_png(180, os.path.join(ICONS, "apple-touch-icon.png"))
    icon_png(192, os.path.join(ICONS, "icon-192.png"))
    icon_png(512, os.path.join(ICONS, "icon-512.png"))
    icon_png(512, os.path.join(ICONS, "icon-maskable-512.png"), inset=0.1)
    print("brand files written")


if __name__ == "__main__":
    main()
