"""Read current theatre and music events from Tiwall (tiwall.com) show pages.

  python3 agent/scrape_tiwall.py --today 2026-10-31 --out data/seed/scraped_tiwall.json

Each show page carries a schema.org Event block: name, director or artist, first and last date,
venue and address. Show times are loaded by script after the page opens, so they are not read here;
the app says "hours: see Tiwall" instead of guessing. Ticket prices and images are not copied.
"""
import argparse
import html
import json
import re
import sys
import time
import http.cookiejar
import urllib.request
from datetime import date, datetime, timedelta

BASE = "https://www.tiwall.com"
UA = {"User-Agent": "Mozilla/5.0 (Pagard research; contact via the project owner)"}
LISTS = {"theater": BASE + "/showcase?filters=s%3Atheater", "music": BASE + "/showcase?filters=s%3Amusic"}


# The site sets a session cookie on the first redirect and loops without it, so keep cookies.
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def get(url, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with OPENER.open(req, timeout=30) as r:
                return r.read().decode("utf-8", errors="ignore")
        except Exception as exc:
            if k == tries - 1:
                print("failed", url, exc, file=sys.stderr)
                return None
            time.sleep(1.5)


def parse_show(page, url, kind):
    m = re.search(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page, flags=re.S)
    if not m:
        return None
    ld = json.loads(m.group(1), strict=False)
    if ld.get("@type") != "Event":
        return None
    loc = ld.get("location") or {}
    name = html.unescape(ld.get("name") or "").strip()
    name = re.sub(r"^(نمایش|کنسرت|تئاتر)\s+", "", name)
    return {
        "slug": url.rsplit("/", 1)[-1],
        "kind": kind,
        "title_fa": name,
        "performer": (ld.get("performer") or "").strip() if isinstance(ld.get("performer"), str) else None,
        "date_start_iso": ld.get("startDate"),
        "date_end_iso": ld.get("endDate"),
        "venue_name_fa": (loc.get("name") or "").strip(),
        "venue_address": (loc.get("address") or "").strip(),
        "source_url": url,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", required=True)
    ap.add_argument("--horizon", type=int, default=21)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    today = date.fromisoformat(args.today)
    shows, seen = [], set()
    for kind, url in LISTS.items():
        listing = get(url) or ""
        slugs = []
        for s in re.findall(r'href="/p/([^"/?#]+)"', listing):
            if s not in slugs:
                slugs.append(s)
        print(kind, "show links:", len(slugs))
        for s in slugs:
            if s in seen:
                continue
            seen.add(s)
            u = "%s/p/%s" % (BASE, s)
            page = get(u)
            time.sleep(0.4)
            if not page:
                continue
            try:
                ev = parse_show(page, u, kind)
            except Exception as exc:
                print("parse failed", u, exc, file=sys.stderr)
                continue
            if ev:
                shows.append(ev)
                print("%-7s %s | %s | %s..%s" % (kind, ev["title_fa"], ev["venue_name_fa"], ev["date_start_iso"], ev["date_end_iso"]))
    keep = []
    for ev in shows:
        try:
            s, e = date.fromisoformat(ev["date_start_iso"]), date.fromisoformat(ev["date_end_iso"])
        except (TypeError, ValueError):
            continue
        if e < today or s > today + timedelta(days=args.horizon):
            continue
        keep.append(ev)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": datetime.utcnow().isoformat(timespec="seconds") + "Z", "events": keep}, f, ensure_ascii=False, indent=1)
    print("kept %d of %d" % (len(keep), len(shows)))


if __name__ == "__main__":
    main()
