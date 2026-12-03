# -*- coding: utf-8 -*-
"""Fills the splash preview template with the real wordmark path and the bundled Estedad subsets."""
import base64, re, sys

app, scratch = sys.argv[1], sys.argv[2]
svg = open(app + "/icons/pagard-logo-fa.svg", encoding="utf-8").read()
path = re.search(r'<path transform="scale\(0\.12\)" d="([^"]+)"', svg).group(1)
b64 = lambda p: base64.b64encode(open(p, "rb").read()).decode("ascii")
html = open(scratch + "/template.html", encoding="utf-8").read()
html = (html.replace("__WM_PATH__", path)
            .replace("__FONT_AR__", b64(app + "/fonts/estedad-arabic-wght-normal.woff2"))
            .replace("__FONT_LA__", b64(app + "/fonts/estedad-latin-wght-normal.woff2")))
open(scratch + "/splash-styles.html", "w", encoding="utf-8").write(html)
print(len(html))
