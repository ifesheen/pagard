import base64, os, re, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(ROOT, "img")
mime = {"jpg": "image/jpeg", "png": "image/png", "svg": "image/svg+xml", "woff2": "font/woff2"}
s = open(os.path.join(ROOT, "template.html"), encoding="utf-8").read()
def sub(m):
    name = m.group(1)
    ext = name.rsplit(".", 1)[1]
    data = base64.b64encode(open(os.path.join(IMG, name), "rb").read()).decode()
    return f"data:{mime[ext]};base64,{data}"
out = re.sub(r"@@([\w\-\.]+)", sub, s)
dst = os.path.join(ROOT, "..", "pagard-case-study-v2.html")
open(dst, "w", encoding="utf-8").write(out)
print(round(len(out) / 1e6, 2), "MB ->", os.path.abspath(dst))
