"""Three candidate Pagard logos, drawn from real Estedad outlines.

The word is shaped with a dotless beh (U+066E) in place of پ so its three dots can be
drawn by hand. Option C stretches the stroke before ر (kashida) into a landing.
"""
import os
import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "Estedad-ExtraBold-arabic.ttf")
OUT = os.path.join(HERE, "options")
INK, BLUE, CORAL, WHITE = "#15172B", "#3452FF", "#FF6A4D", "#FFFFFF"


def shape(text):
    """Outline path plus per-cluster bounds (font units, y up) for placing dots."""
    blob = hb.Blob.from_file_path(FONT)
    font = hb.Font(hb.Face(blob))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {})
    tt = TTFont(FONT)
    gs, order = tt.getGlyphSet(), tt.getGlyphOrder()
    pen = SVGPathPen(gs)
    x, boxes = 0, {}
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        gx = x + pos.x_offset
        gs[name].draw(TransformPen(pen, (1, 0, 0, -1, gx, -pos.y_offset)))
        bp = BoundsPen(gs)
        gs[name].draw(bp)
        if bp.bounds:
            x0, y0, x1, y1 = bp.bounds
            boxes[info.cluster] = (gx + x0, gx + x1, y0, y1)
        x += pos.x_advance
    return pen.getCommands(), x, boxes, tt["head"].unitsPerEm


def wordmark(text, dots, extra="", ink=INK, s=0.12, pad=40):
    d, width, boxes, upem = shape(text)
    bl, br, bottom, _ = boxes[0]  # the dotless beh
    cx, r = (bl + br) / 2, 0.075 * upem
    marks = [f'<circle cx="{(cx + dx * r) * s:.1f}" cy="{(-bottom + dy * r) * s:.1f}" r="{r * s:.1f}" fill="{col or ink}"/>'
             for dx, dy, col in dots]
    asc, desc = 0.95 * upem, 0.62 * upem
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-pad} {-asc * s:.1f} {width * s + 2 * pad:.1f} {(asc + desc) * s:.1f}">'
            f'<path transform="scale({s})" d="{d}" fill="{ink}"/>{"".join(marks)}{extra(boxes, s, r) if extra else ""}</svg>')


def icon(inner, bg=BLUE):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><rect width="120" height="120" rx="27" fill="{bg}"/>{inner}</svg>'


PE_DOTS = [(-1.15, 2.6, None), (1.15, 2.6, None), (0, 4.6, None)]  # the usual triangle under پ


def main():
    os.makedirs(OUT, exist_ok=True)
    opts = {}
    # A: the dots climb like a small staircase toward the reading direction; the top step is coral.
    opts["a-stair-dots"] = wordmark("ٮاگرد", [(1.5, 5.4, None), (0, 3.8, None), (-1.5, 2.2, CORAL)])
    opts["a-stair-dots-icon"] = icon(f'<circle cx="80" cy="76" r="11" fill="{WHITE}"/><circle cx="60" cy="56" r="11" fill="{WHITE}"/><circle cx="40" cy="36" r="11" fill="{CORAL}"/>')
    # B: an ordinary پ with its lowest dot in coral: the one point where you stop.
    dots_b = [(-1.15, 2.6, None), (1.15, 2.6, None), (0, 4.6, CORAL)]
    opts["b-one-coral-dot"] = wordmark("ٮاگرد", dots_b)
    opts["b-one-coral-dot-icon"] = icon(
        f'<g transform="translate(60 60)"><circle cx="-12" cy="-6" r="11" fill="{WHITE}"/><circle cx="12" cy="-6" r="11" fill="{WHITE}"/><circle cx="0" cy="16" r="11" fill="{CORAL}"/></g>')

    # C: a stretched stroke (kashida) before ر is the landing; a coral dot rests on it.
    def rest_on_kashida(boxes, s, r):
        xs = [boxes[c] for c in boxes if 3 <= c <= 5]
        x0, x1 = min(b[0] for b in xs), max(b[1] for b in xs)
        top = max(b[3] for b in xs)
        return f'<circle cx="{(x0 + x1) / 2 * s:.1f}" cy="{(-top - r * 1.15) * s:.1f}" r="{r * 1.1 * s:.1f}" fill="{CORAL}"/>'
    opts["c-kashida-landing"] = wordmark("ٮاگـــرد", PE_DOTS, extra=rest_on_kashida)
    opts["c-kashida-landing-icon"] = icon(f'<rect x="24" y="70" width="72" height="12" rx="6" fill="{WHITE}"/><circle cx="60" cy="52" r="13" fill="{CORAL}"/>')
    for k, svg in opts.items():
        with open(os.path.join(OUT, k + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    print("written:", ", ".join(sorted(os.listdir(OUT))))


if __name__ == "__main__":
    main()
