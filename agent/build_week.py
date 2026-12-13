"""Turn the Gallery Info and Tiwall readings into pipeline extractions and place records.

  python3 agent/build_week.py

Reads   data/seed/scraped_galleryinfo.json, data/seed/scraped_tiwall.json
Writes  data/seed/extracted_week_galleryinfo.json, data/seed/extracted_week_tiwall.json,
        data/seed/places_week.json (places with exact coordinates from Gallery Info)

Nothing is invented: titles, artists, dates, hours, closed days and addresses are copied as the
sources state them. Where a source does not say (discipline, show times) the field stays empty.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quality import key_text  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SEED = os.path.join(ROOT, "data", "seed")

# Cities other than Tehran that appear in Tiwall venue names or addresses.
OTHER_CITIES = ["رشت", "اصفهان", "شیراز", "مشهد", "تبریز", "کرج", "کرمان", "اهواز", "قم", "یزد", "بابل", "ساری",
                "همدان", "ارومیه", "زنجان", "قزوین", "اراک", "کرمانشاه", "سنندج", "بندرعباس", "گرگان", "آمل",
                "بجنورد", "ایلام", "خرم‌آباد", "سمنان", "شهرکرد", "بیرجند", "زاهدان", "یاسوج", "اردبیل", "ورامین",
                "جهرم", "فیروزآباد", "ملایر", "گنبد", "تنکابن", "دزفول", "رضوانشهر", "خمینی شهر", "خمینی‌شهر",
                "نجف‌آباد", "کاشان", "رفسنجان", "بوشهر", "قشم", "کیش", "مراغه", "خوی", "ساوه", "نوشهر", "چالوس",
                "بروجرد", "اسلام‌شهر", "شهریار", "پردیس", "نظرآباد", "دماوند", "بهارستان",
                "انزلی", "نجف آباد", "نجف‌آباد", "گچساران", "سیرجان", "گلپایگان", "دلیجان",
                "نسیم شهر", "سبزوار", "صومعه سرا", "صومعه‌سرا", "شاهرود"]


def is_tehran(venue, address):
    """Tiwall lists the whole country. Keep a show unless the venue or address names another city."""
    parts = [p.strip() for p in venue.split(" - ")]
    if any(p == city or p.endswith(" " + city) for p in parts[1:] for city in OTHER_CITIES):
        return False
    first = re.split(r"[،,]", (address or "").strip())[0].strip()
    if first in OTHER_CITIES or any(first.startswith(c + " (") for c in OTHER_CITIES):
        return False
    return not any(c in venue.replace("تئاتر شهر", "").replace("تئاترشهر", "") for c in OTHER_CITIES if len(c) >= 3)


# Venue names on Tiwall that are the same place as one already in galleries.json.
TIWALL_ALIASES = {"تئاتر شهر": "city-theater", "تالار وحدت": "vahdat-hall", "تالار رودکی": "rudaki-hall"}

DESIGN = {"graphic_design", "architecture", "ceramics_craft", "textile", "jewelry", "product_design", "fashion"}


def load(name, default=None):
    path = os.path.join(SEED, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def area_from_address(addr):
    """The street or neighbourhood named in the source address, as written."""
    parts = [p.strip() for p in re.split(r"[،,]", addr or "") if p.strip()]
    if parts and parts[0] == "تهران":
        parts = parts[1:]
    if not parts:
        return "تهران"
    seg = parts[0]
    m = re.search(r"\(([^)]+)\)", seg)
    if m:
        return m.group(1).strip()
    return re.sub(r"^(خیابان|بلوار|میدان|بزرگراه|کوچه|شهرک)\s+", "", seg).strip() or "تهران"


def place_id_gi(url):
    m = re.search(r"/Gallery/fa/(\d+)", url or "")
    return "gi-" + m.group(1) if m else None


def merge_other_sources(tw_events):
    """Where Tiwall and another source list the same show, keep one record with both sources.

    City Theater plays: the official autumn programme (month only) is the second source for the
    Tiwall record, which has exact dates. Concerts: Tiwall is the ticket seller and a further
    source for the cross-checked music list. What neither covers stays as it was.
    """
    ana = load("extracted_citytheater_1405-07-07.json", {"events": [], "source_url": ""})
    # The programme lists some entries as several works at once ("بشنو/ تا یک بشمار/ زمین و چرخ"): split them.
    parts = []
    for a in ana["events"]:
        names = [n.strip() for n in re.split(r"/", a.get("title_fa", "")) if n.strip()]
        for n in names or [a.get("title_fa")]:
            parts.append(dict(a, title_fa=n))
    covered = set()
    music = load("handchecked_music.json", {"events": []})
    hand = music["events"]
    keep = []

    def same_show(a, b):
        x, y = key_text(a).replace(" ", ""), key_text(b).replace(" ", "")
        return bool(x and y) and (x == y or (len(x) >= 5 and (x in y or y in x)) or y.startswith(x) or x.startswith(y))

    for e in tw_events:
        k = key_text(e["title_fa"])
        if "تئاترشهر" in e["venue_name_fa"].replace(" ", "") or "تئاتر شهر" in e["venue_name_fa"]:
            for i, a in enumerate(parts):
                if same_show(a["title_fa"], e["title_fa"]):
                    covered.add(i)
                    e["also_sources"] = [ana["source_url"]]
                    e["corroborations"] = 1
        if e["domain_hint"] == "music":
            match = next((h for h in hand if k and same_show(h["title_fa"].replace("کنسرت ", ""), e["title_fa"])), None)
            if match:
                match["also_sources"] = match.get("also_sources", []) + [e["source_url"]]
                match["corroborations"] = min(match.get("corroborations", 0) + 1, 2)
                continue
        keep.append(e)
    with open(os.path.join(SEED, "extracted_week_music.json"), "w", encoding="utf-8") as f:
        json.dump(music, f, ensure_ascii=False, indent=1)
    rest = [a for i, a in enumerate(parts) if i not in covered]
    with open(os.path.join(SEED, "extracted_week_citytheater.json"), "w", encoding="utf-8") as f:
        json.dump(dict(ana, events=rest, _comment="City Theater autumn programme (month only), minus the plays Tiwall lists with exact dates."), f, ensure_ascii=False, indent=1)
    used_ana = covered
    print("City Theater plays merged with Tiwall: %d; left as month-only: %d" % (len(used_ana), len(rest)))
    return keep


def main():
    gi = load("scraped_galleryinfo.json", {"events": []})["events"]
    tw = load("scraped_tiwall.json", {"events": []})["events"]
    overrides = load("discipline_overrides.json", {})
    places = {}
    gi_events = []
    for e in gi:
        pid = place_id_gi(e.get("gallery_url"))
        if pid and pid not in places and e.get("lat"):
            places[pid] = {
                "id": pid, "name_fa": e["venue_name_fa"], "name_en": None, "kind": "gallery",
                "area_fa": area_from_address(e["venue_address"]), "area_en": None,
                "address": e["venue_address"],
                "geo": {"lat": e["lat"], "lon": e["lon"], "precision": "exact", "via": "Gallery Info"},
                "sources": [e["gallery_url"]], "match": [],
            }
        solo = "انفرادی" in (e.get("kind") or "")
        discs = overrides.get(str(e["gi_id"])) or e.get("disciplines") or []
        gi_events.append({
            "title_fa": e["title_fa"], "type": "exhibition",
            "venue_name_fa": e["venue_name_fa"], "venue_address": e["venue_address"],
            "date_start_iso": e["date_start_iso"], "date_end_iso": e["date_end_iso"],
            "hours": e.get("hours"), "closed_days": e.get("closed_days") or [],
            "disciplines": discs, "domain_hint": "visual_art",
            "participants": [e["performer"]] if solo and e.get("performer") else [],
            "about_fa": ("%s %s در %s." % (e["kind"], e["performer"], e["venue_name_fa"])) if solo and e.get("performer")
                        else "%s در %s." % (e["kind"], e["venue_name_fa"]),
            "source_url": e["source_url"], "source_tier": 2,
            "notes": "Read from the Gallery Info event page. Statement and images not copied.",
        })
    with open(os.path.join(SEED, "extracted_week_galleryinfo.json"), "w", encoding="utf-8") as f:
        json.dump({"_comment": "Gallery Info event pages, read by agent/scrape_galleryinfo.py.",
                   "source_url": "https://www.galleryinfo.ir/", "source_published": "9 آبان 1405", "context_year": 1405,
                   "events": gi_events}, f, ensure_ascii=False, indent=1)

    tw_events = []
    for e in tw:
        venue = e["venue_name_fa"]
        if not is_tehran(venue, e["venue_address"]):
            continue
        base = venue.split(" - ")[0].strip()
        pid = TIWALL_ALIASES.get(base)
        if not pid and base:
            pid = "tw-" + re.sub(r"\s+", "-", base)
            places.setdefault(pid, {
                "id": pid, "name_fa": base, "name_en": None, "kind": "hall",
                "area_fa": area_from_address(e["venue_address"]), "area_en": None,
                "address": e["venue_address"], "geo": None,
                "sources": ["https://www.tiwall.com/"], "match": [],
            })
        music = e["kind"] == "music"
        tw_events.append({
            "title_fa": e["title_fa"], "type": "other",
            "venue_name_fa": venue, "venue_address": e["venue_address"],
            "date_start_iso": e["date_start_iso"], "date_end_iso": e["date_end_iso"],
            "disciplines": [] if music else ["drama"], "domain_hint": "music" if music else "theater",
            "participants": [e["performer"]] if e.get("performer") else [],
            "source_url": e["source_url"], "source_tier": 2,
            "notes": "Read from the Tiwall show page. Show times load by script and are not read; the app says so.",
        })
    tw_events = merge_other_sources(tw_events)
    with open(os.path.join(SEED, "extracted_week_tiwall.json"), "w", encoding="utf-8") as f:
        json.dump({"_comment": "Tiwall show pages, read by agent/scrape_tiwall.py.",
                   "source_url": "https://www.tiwall.com/", "source_published": "9 آبان 1405", "context_year": 1405,
                   "events": tw_events}, f, ensure_ascii=False, indent=1)
    new_places = [p for p in places.values() if not (p["id"] in TIWALL_ALIASES.values())]
    with open(os.path.join(SEED, "places_week.json"), "w", encoding="utf-8") as f:
        json.dump({"places": new_places}, f, ensure_ascii=False, indent=1)
    print("Gallery Info events: %d, Tiwall events: %d, places: %d" % (len(gi_events), len(tw_events), len(new_places)))
    hits = [(e["gi_id"], e["title_fa"], e.get("statement_hits")) for e in gi if set(e.get("statement_hits") or []) & DESIGN]
    for h in hits:
        print("design words in the statement, check by hand:", h)


if __name__ == "__main__":
    main()
