"""Read the current Tehran exhibitions from Gallery Info (galleryinfo.ir) event pages.

  python3 agent/scrape_galleryinfo.py --today 2026-10-31 --out data/seed/scraped_galleryinfo.json

Only facts are taken: title, artist, dates, hours, closed days, address and coordinates, plus the
link back to the event page. The artist's statement and the images are not copied. Each event page
carries a schema.org Event block with exact coordinates, which is where the map positions come from.
"""
import argparse
import html
import json
import re
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta

BASE = "https://www.galleryinfo.ir"
UA = {"User-Agent": "Mozilla/5.0 (Pagard research; contact via the project owner)"}
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# Words in the title or statement that point to a discipline. Only clear words count;
# anything else stays unclassified rather than guessed.
KEYWORDS = [
    ("photography", ["عکاسی", "عکس ", "فوتوگرافی", "عکاس"]),
    ("sculpture", ["مجسمه", "پیکره"]),
    ("calligraphy", ["خوشنویسی", "نستعلیق", "خط نگاری", "خط‌نگاری"]),
    ("graphic_design", ["پوستر", "طراحی گرافیک", "گرافیک"]),
    ("illustration", ["تصویرسازی"]),
    ("ceramics_craft", ["سفال", "سرامیک", "کاشی"]),
    ("textile", ["پارچه", "منسوجات", "قالی", "گلیم", "کچه"]),
    ("jewelry", ["جواهر", "زیورآلات"]),
    ("architecture", ["معماری"]),
    ("product_design", ["طراحی صنعتی", "دیزاین صنعتی", "طراحی محصول"]),
    ("interior_design", ["طراحی داخلی", "معماری داخلی", "دکوراسیون"]),
    ("furniture_design", ["مبلمان", "طراحی مبل"]),
    ("fashion", ["طراحی لباس", "طراحی مد", "مد و لباس"]),
    ("urban_landscape", ["طراحی شهری", "طراحی منظر"]),
    ("typography", ["تایپوگرافی", "طراحی حروف"]),
    ("motion", ["موشن گرافیک", "انیمیشن"]),
    ("ux_digital", ["تجربه کاربری", "طراحی رابط"]),
    ("installation", ["چیدمان", "اینستالیشن"]),
    ("drawing", ["طراحی و ", "راپید", "طراحی با"]),
    ("printmaking", ["چاپ دستی", "گراور", "لینوکات", "سیلک"]),
    ("painting", ["نقاشی", "بوم", "رنگ و روغن", "رنگ‌روغن", "آبرنگ", "اکریلیک"]),
]


def get(url, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", errors="ignore")
        except Exception as exc:  # network hiccup: wait and try again
            if k == tries - 1:
                print("failed", url, exc, file=sys.stderr)
                return None
            time.sleep(1.5)


def text_lines(page):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    s = html.unescape(re.sub(r"<[^>]+>", "\n", s))
    return [l.strip() for l in s.split("\n") if l.strip()]


def after(lines, label, start=0):
    for i in range(start, len(lines)):
        if lines[i].startswith(label):
            rest = lines[i][len(label):].lstrip(":： ").strip()
            return rest or (lines[i + 1] if i + 1 < len(lines) else None)
    return None


def parse_us_date(s):
    m = re.match(r"(\d+)/(\d+)/(\d{4})", s or "")
    return date(int(m.group(3)), int(m.group(1)), int(m.group(2))) if m else None


def guess_disciplines(text):
    out = []
    for slug, words in KEYWORDS:
        if any(w in text for w in words) and slug not in out:
            out.append(slug)
    return out[:2]


def parse_event(page, url):
    m = re.search(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page, flags=re.S)
    if not m:
        return None
    ld = json.loads(m.group(1).replace("\t", " "), strict=False)
    loc = ld.get("location", {})
    addr = loc.get("address", {})
    lines = text_lines(page)
    # The visible block starts at the title line just above "گردآوری:".
    try:
        k = lines.index("گردآوری:")
    except ValueError:
        k = next((i for i, l in enumerate(lines) if l == ld.get("name")), 0) + 1
    block = lines[k:k + 40]
    kind = next((l for l in block if l.startswith("نمایشگاه") or "اجرا" in l or l.startswith("پروژه")), "نمایشگاه")
    hours = None
    opening_hours = None
    for i, l in enumerate(block):
        if l.startswith("ساعات کار افتتاحیه"):
            opening_hours = (l.split(":", 1)[1].strip() if ":" in l and l.split(":", 1)[1].strip() else block[i + 1])
        elif l.startswith("ساعات کار") and not l.startswith("ساعات کار افتتاحیه"):
            hours = (l.split(":", 1)[1].strip() if ":" in l and l.split(":", 1)[1].strip() else block[i + 1])
    closed = after(block, "روزهای تعطیل")
    closed_days = []
    if closed and "ندارد" not in closed and "-" != closed.strip():
        for part in re.split(r"[،,]| و ", closed):
            w = part.replace("‌ها", "").replace("ها", "").strip()
            if w in ("شنبه", "یکشنبه", "دوشنبه", "سه شنبه", "سه‌شنبه", "چهارشنبه", "پنج شنبه", "پنجشنبه", "جمعه"):
                closed_days.append(w.replace("سه‌شنبه", "سه شنبه"))
    # Statement text is read only to classify the discipline, never stored.
    stmt = ""
    if "بیانیه" in lines:
        i = [j for j, l in enumerate(lines) if l == "بیانیه"][-1]
        stmt = " ".join(lines[i + 1:i + 40])[:1500]
    start = parse_us_date(ld.get("startDate"))
    end = parse_us_date(ld.get("endDate"))
    perf = (ld.get("performer") or {}).get("name")
    geo = loc.get("geo") or {}
    return {
        "gi_id": int(re.search(r"/Event/fa/(\d+)", url).group(1)),
        "title_fa": (ld.get("name") or "").strip(),
        "kind": kind,
        "date_start_iso": start.isoformat() if start else None,
        "date_end_iso": end.isoformat() if end else None,
        "hours": hours.translate(DIGITS) if hours and re.search(r"\d|[۰-۹]", hours) else None,
        "opening_hours": opening_hours,
        "closed_days": closed_days,
        "venue_name_fa": (loc.get("name") or "").strip(),
        "venue_address": (addr.get("streetAddress") or "").strip(),
        "city": addr.get("addressLocality"),
        "lat": float(geo["latitude"]) if geo.get("latitude") else None,
        "lon": float(geo["longitude"]) if geo.get("longitude") else None,
        "gallery_url": loc.get("url"),
        "email": addr.get("email") or None,
        "performer": perf,
        "disciplines": guess_disciplines((ld.get("name") or "") + " " + kind),
        "statement_hits": [d for d in guess_disciplines(stmt) if d not in ("painting", "drawing", "installation")],
        "source_url": url,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", required=True, help="YYYY-MM-DD, Tehran date")
    ap.add_argument("--horizon", type=int, default=21, help="days ahead to include")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    today = date.fromisoformat(args.today)
    home = get(BASE + "/") or ""
    ids = sorted({int(i) for i in re.findall(r"Event/fa/(\d+)", home)})
    print("event links on the home page:", len(ids))
    events = []
    for n, i in enumerate(ids):
        url = "%s/Event/fa/%d" % (BASE, i)
        page = get(url)
        time.sleep(0.4)
        if not page:
            continue
        try:
            ev = parse_event(page, url)
        except Exception as exc:
            print("parse failed", url, exc, file=sys.stderr)
            continue
        if not ev:
            continue
        events.append(ev)
        print("%2d %s | %s | %s..%s" % (n, ev["title_fa"], ev["venue_name_fa"], ev["date_start_iso"], ev["date_end_iso"]))
    keep = []
    for ev in events:
        s, e = ev["date_start_iso"], ev["date_end_iso"]
        if ev["city"] != "تهران":
            continue
        if e and date.fromisoformat(e) < today:
            continue  # already over
        if s and date.fromisoformat(s) > today + timedelta(days=args.horizon):
            continue
        keep.append(ev)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": datetime.utcnow().isoformat(timespec="seconds") + "Z", "events": keep}, f, ensure_ascii=False, indent=1)
    print("kept %d of %d" % (len(keep), len(events)))


if __name__ == "__main__":
    main()
