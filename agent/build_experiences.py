"""Turn the Tiwall workshop and experience readings into pipeline extractions and places.

  python3 agent/build_experiences.py --today 2026-11-01

Reads   data/seed/scraped_experiences.json, data/seed/handchecked_experiences.json (optional)
Writes  data/seed/extracted_week_experiences.json, data/seed/places_experiences.json

Kept: Tehran venues named on the page, courses and workshops that have not ended and start within
a month, and listed experiences. Dropped: performances (they belong to Theatre), online and
venue-less entries, and listings that run for decades. The category comes from clear words in the
title; anything else stays uncategorised rather than guessed.
"""
import argparse
import json
import os
import re
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_week import area_from_address, is_tehran  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SEED = os.path.join(ROOT, "data", "seed")

# discipline slug -> words in the title. First match wins.
CATEGORY = [
    ("games_play", ["مافیا"]),
    ("art_workshop", ["طراحی صحنه", "نقاشی", "زیبا"]),
    ("performing_class", ["بازیگری", "بازی‌گر", "تئاتر", "تیاتر", "موسیقی", "صدا", "نمایش", "کارگردان", "بایدها", "سماع"]),
    ("talk_course", ["فیلمنامه", "سناریو", "تهیه‌کنندگی", "تبلیغات", "فلسفه", "ادبی", "بیهقی", "هرمونوتیک", "عکاسی", "سینما"]),
]


def load(name, default=None):
    path = os.path.join(SEED, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def category(title):
    for slug, words in CATEGORY:
        if any(w in title for w in words):
            return [slug]
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", required=True)
    args = ap.parse_args()
    today = date.fromisoformat(args.today)
    horizon = today + timedelta(days=30)
    raw = load("scraped_experiences.json", {"events": []})["events"]
    events, places = [], {}
    for e in raw:
        venue = e["venue_name_fa"]
        if not venue or venue == "تهران" or not is_tehran(venue, e["venue_address"]):
            continue
        title = e["title_fa"]
        is_course = title.startswith(("دوره آموزشی", "کارگاه")) or e["kind"] == "experience"
        if not is_course or "آنلاین" in title:
            continue
        s, en = date.fromisoformat(e["date_start_iso"]), date.fromisoformat(e["date_end_iso"])
        if s > horizon or en < today or en.year > 2028:
            continue
        title = re.sub(r"^دوره آموزشی\s+", "", title)
        base = venue.split(" - ")[0].strip()
        pid = "tw-" + re.sub(r"\s+", "-", base)
        places.setdefault(pid, {
            "id": pid, "name_fa": base, "name_en": None, "kind": "center",
            "area_fa": area_from_address(e["venue_address"]), "area_en": None,
            "address": e["venue_address"], "geo": None,
            "sources": ["https://www.tiwall.com/"], "match": [],
        })
        twin = next((x for x in events if (x["title_fa"], x["venue_name_fa"], x["date_start_iso"], x["date_end_iso"])
                     == (title, venue, e["date_start_iso"], e["date_end_iso"])), None)
        if twin:  # Tiwall lists the same course under two pages; keep one record and both links
            twin.setdefault("also_sources", []).append(e["source_url"])
            continue
        events.append({
            "title_fa": title, "type": "workshop",
            "venue_name_fa": venue, "venue_address": e["venue_address"],
            "date_start_iso": e["date_start_iso"], "date_end_iso": e["date_end_iso"],
            "disciplines": category(title), "domain_hint": "experience",
            "participants": [e["performer"]] if e.get("performer") else [],
            "source_url": e["source_url"], "source_tier": 2,
            "notes": "Read from the Tiwall page. Session times and price load by script and are not read; the app says so.",
        })
    events += (load("handchecked_experiences.json", {"events": []}))["events"]
    with open(os.path.join(SEED, "extracted_week_experiences.json"), "w", encoding="utf-8") as f:
        json.dump({"_comment": "Tiwall workshop and experience pages, read by agent/scrape_experiences.py.",
                   "source_url": "https://www.tiwall.com/", "source_published": "10 آبان 1405", "context_year": 1405,
                   "events": events}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(SEED, "places_experiences.json"), "w", encoding="utf-8") as f:
        json.dump({"places": list(places.values())}, f, ensure_ascii=False, indent=1)
    print("experience events: %d, places: %d" % (len(events), len(places)))
    for ev in events:
        print(" ", ev["disciplines"], ev["title_fa"], "|", ev["venue_name_fa"], ev["date_start_iso"], ev["date_end_iso"])


if __name__ == "__main__":
    main()
