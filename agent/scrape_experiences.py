"""Read workshops, classes and experiences from Tiwall's "general" and "tourism" listings.

  python3 agent/scrape_experiences.py --today 2026-11-01 --out data/seed/scraped_experiences.json

Same facts as scrape_tiwall.py: name, organiser, first and last date, venue and address, plus the
description line and the price when the page states them. Whole-country listings; the build step keeps Tehran.
"""
import argparse
import json
import re
import sys
import time
from datetime import date, datetime

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from scrape_tiwall import BASE, get, parse_show  # noqa: E402

LISTS = {"workshop": BASE + "/showcase?filters=s%3Ageneral", "experience": BASE + "/showcase?filters=s%3Atourism"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", required=True)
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
        print(kind, "links:", len(slugs))
        for s in slugs:
            if s in seen:
                continue
            seen.add(s)
            u = "%s/p/%s" % (BASE, s)
            page = get(u)
            time.sleep(0.3)
            if not page:
                continue
            try:
                ev = parse_show(page, u, kind)
            except Exception as exc:
                print("parse failed", u, exc, file=sys.stderr)
                continue
            if not ev:
                continue
            m = re.search(r'<meta[^>]*name="description"[^>]*content="([^"]*)"', page)
            ev["description"] = m.group(1).strip() if m else None
            shows.append(ev)
            print("%-10s %s | %s | %s..%s" % (kind, ev["title_fa"], ev["venue_name_fa"], ev["date_start_iso"], ev["date_end_iso"]))
    keep = []
    for ev in shows:
        try:
            e = date.fromisoformat(ev["date_end_iso"])
        except (TypeError, ValueError):
            continue
        if e >= today:
            keep.append(ev)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": datetime.utcnow().isoformat(timespec="seconds") + "Z", "events": keep}, f, ensure_ascii=False, indent=1)
    print("kept %d of %d" % (len(keep), len(shows)))


if __name__ == "__main__":
    main()
