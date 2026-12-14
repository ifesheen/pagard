"""Export pipeline output into the single JSON file the app reads.

  python3 agent/export_app.py            -> app/data/app-data.json

Only public fields leave the pipeline. Internal English notes stay behind; the
app gets flags (conflict, review state) and shows its own localised wording.
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quality import key_text  # noqa: E402
from listing_photos import remote_photo  # noqa: E402
from run import source_key  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SEED = os.path.join(ROOT, "data", "seed")
OUT = os.path.join(ROOT, "app", "data", "app-data.json")


def load(name):
    with open(os.path.join(SEED, name), encoding="utf-8") as f:
        return json.load(f)


def event_id(item):
    return hashlib.sha1(item["dedupe_key"].encode("utf-8")).hexdigest()[:10]


def public_event(item):
    r = item["record"]
    return {
        "id": event_id(item),
        "type": r["type"],
        "domain": r["domain"],
        "disciplines": r["disciplines"],
        "title_fa": r["title_fa"],
        "title_en": r["title_en"],
        "venue": {"name_fa": r["venue_name_fa"], "name_en": r["venue_name_en"],
                  "address": r["venue_address"]},
        "starts_at": r["starts_at"],
        "ends_at": r["ends_at"],
        "opening_at": r["opening_at"],
        "daily_hours": r["daily_hours"],
        "closed_weekdays": r["closed_weekdays"],
        "participants": r["participants"],
        "organizer": r.get("organizer"),
        "price": r["price"],
        "source_url": r["source_url"],
        "also_sources": r.get("also_sources", []),
        "source_published": item.get("source_published"),
        "review": item["review"],
        "confidence": item["confidence"],
        "conflict": "sources disagree, see notes" in item["problems"],
        "corroborated": item.get("corroborations", 0) > 0,
        "date_precision": r.get("date_precision", "day"),
        "start_time": r.get("start_time"),
        "about_fa": r.get("about_fa"),
        "about_en": r.get("about_en"),
    }


def with_image(key, credits, kind="venue", label_fa=None, label_en=None):
    """Attach a credited photo, or None so the app draws a generated cover.

    kind says what the photo shows, so the app can be honest about it:
    venue (the place itself), area (the neighbourhood), sample (a similar scene, not this event).
    """
    c = credits.get(key) if key else None
    if not c:
        return None
    return {"src": c["file"], "credit": "%s, %s" % (c["author"], c["license"]), "page": c["page"],
            "kind": kind, "label_fa": label_fa, "label_en": label_en}


# Neighbourhood photos, by the area name the place lists.
AREA_PHOTO = {"کریم‌خان": ("area-karimkhan", "کریم‌خان", "Karim Khan"), "سنایی": ("area-karimkhan", "کریم‌خان", "Karim Khan"),
              "ایرانشهر": ("area-iranshahr", "ایرانشهر", "Iranshahr"), "ونک": ("area-vanak", "ونک", "Vanak"),
              "شریعتی": ("area-shariati", "شریعتی", "Shariati"), "نارمک": ("area-narmak", "نارمک", "Narmak"),
              "هفت تیر": ("area-haft-tir", "هفت تیر", "Haft-e Tir")}
# Similar-scene photos by discipline, used only when there is no photo of the venue.
SAMPLE_PHOTO = {"drama": ("sample-stage", "عکس نمونه: اجرایی دیگر در تئاتر شهر", "Sample: another production at the City Theater"),
                "calligraphy": ("sample-calligraphy", "عکس نمونه: خط نستعلیق", "Sample: nastaliq calligraphy")}


def area_image(place, credits):
    a = AREA_PHOTO.get(place.get("area_fa"))
    return with_image(a[0], credits, "area", "عکس محله: " + a[1], "Neighbourhood: " + a[2]) if a else None


def sample_image(disciplines, credits):
    for d in disciplines:
        if d in SAMPLE_PHOTO:
            k, fa, en = SAMPLE_PHOTO[d]
            return with_image(k, credits, "sample", fa, en)
    return None


def tehran_photo(credits):
    return with_image("area-karimkhan", credits, "area", "نمایی از کریم‌خان تهران", "Karim Khan Boulevard, Tehran")


def category_photo(domain, disciplines, credits):
    sample = sample_image(disciplines, credits)
    if sample:
        return sample
    key, fa, en = {
        "theater": ("sample-stage", "عکس نمونه از یک اجرای تئاتر", "Illustrative photo of a theater production"),
        "music": ("vahdat-hall", "عکس نمونه از یک کنسرت در تالار وحدت", "Illustrative concert photo at Vahdat Hall"),
        "visual_art": ("tmoca", "عکس نمونه از موزهٔ هنرهای معاصر تهران", "Illustrative photo of Tehran's contemporary art museum"),
    }.get(domain, ("artists-house", "عکس نمونه از خانهٔ هنرمندان ایران", "Illustrative photo of the Iranian Artists Forum"))
    return with_image(key, credits, "sample", fa, en)


def verified_reference(photo):
    if isinstance(photo, dict):
        return remote_photo(photo.get("src"), photo.get("page") or "", photo.get("kind"))
    return None


def with_fallback(primary, fallback):
    return {**primary, "fallback": fallback} if primary else fallback


def listing_images(overrides):
    path = os.path.join(SEED, "listing_photos.json")
    curated = load("listing_photos.json") if os.path.isfile(path) else {}
    automatic_name = "extracted_weekly_automatic.json"
    automatic = overrides.get(automatic_name)
    if automatic is None:
        automatic = load(automatic_name) if os.path.isfile(os.path.join(SEED, automatic_name)) else {}
    events = {source_key(url): verified_reference(photo) for url, photo in curated.get("events", {}).items()}
    for row in automatic.get("events", []):
        photo = verified_reference(row.get("photo"))
        if photo and photo["kind"] == "event":
            events[source_key(row["source_url"])] = photo
    return events, curated.get("places", {})


# Venue names that are a part of a place already known by another name.
VENUE_ALIASES = {"تئاتر شهر": "city-theater", "تالار وحدت": "vahdat-hall", "تالار رودکی": "rudaki-hall",
                 "فرهنگسرای نیاوران": "niavaran", "هتل اسپیناس": "spinas"}


def merge_places(galleries, overrides=None):
    """Add the places read this week; where one is already known, take its real name and exact position."""
    have = {key_text(g["name_fa"]): g for g in galleries}
    by_id = {g["id"]: g for g in galleries}
    for name in ("places_week.json", "places_music.json", "places_experiences.json", "places_automatic.json"):
        path = os.path.join(SEED, name)
        source = (overrides or {}).get(name)
        if source is None and not os.path.exists(path):
            continue
        for p in (source if source is not None else load(name))["places"]:
            known = by_id.get(p["id"]) or have.get(key_text(p["name_fa"]))
            if known is None:
                entry = dict(p)
                galleries.append(entry)
                have[key_text(p["name_fa"])] = entry
                by_id[p["id"]] = entry
            elif p.get("geo") and p["geo"]["precision"] == "exact":
                known["geo"] = p["geo"]
                known.pop("name_fa_guess", None)
                known["sources"] = sorted(set(known.get("sources", []) + p.get("sources", [])))
            if known and name == "places_automatic.json":
                if p.get("address"):
                    known["address"] = p["address"]
                known["sources"] = sorted(set(known.get("sources", []) + p.get("sources", [])))
                if p.get("photo"):
                    known["photo"] = p["photo"]
    return galleries


def gallery_for(venue, by_en, by_fa, by_id):
    name_fa = (venue.get("name_fa") or "").strip()
    if not name_fa and not venue.get("name_en"):
        return None
    if venue.get("name_en") in by_en:
        return by_en[venue["name_en"]]
    if key_text(name_fa) in by_fa:
        return by_fa[key_text(name_fa)]
    for alias, pid in VENUE_ALIASES.items():
        if alias in name_fa and pid in by_id:
            return pid
    base = name_fa.split(" - ")[0].strip()
    pid = "tw-" + re.sub(r"\s+", "-", base)
    if pid in by_id:
        return pid
    return by_fa.get(key_text(base))


def build_document(overrides=None):
    overrides = overrides or {}
    events_by_id = {}
    event_aliases = {}
    for item in overrides["events.json"] if "events.json" in overrides else load("events.json"):
        event = public_event(item)
        events_by_id.setdefault(event["id"], event)
        for key in item.get("alias_keys", []):
            event_aliases[event_id({"dedupe_key": key})] = event["id"]
    events = list(events_by_id.values())
    with open(os.path.join(ROOT, "app", "media", "credits.json"), encoding="utf-8") as f:
        credits = json.load(f)
    galleries = merge_places(load("galleries.json")["galleries"], overrides)
    visits_path = os.path.join(SEED, "museum_visits.json")
    visits = overrides.get("museum_visits.json")
    if visits is None:
        visits = load("museum_visits.json") if os.path.exists(visits_path) else {}
    for gallery in galleries:
        visit = visits.get(gallery["id"])
        if visit and gallery["kind"] == "museum":
            gallery.update({k: v for k, v in visit.items() if k != "source"})
            gallery["sources"] = list(dict.fromkeys([visit["source"], *gallery.get("sources", [])]))
    by_venue = {m: g["id"] for g in galleries for m in g.get("match", [])}
    by_fa = {key_text(g["name_fa"]): g["id"] for g in galleries}
    by_id = {g["id"]: g for g in galleries}
    for e in events:
        e["gallery_id"] = gallery_for(e["venue"], by_venue, by_fa, by_id)
    used = {e["gallery_id"] for e in events}
    galleries = [g for g in galleries if g["id"] in used or not g["id"].startswith(("tw-", "gi-"))]
    source_images, place_images = listing_images(overrides)
    for g in galleries:
        local = with_image(g.get("image"), credits)
        if not local and g["id"] in {"iranmall-expo", "arena-iranmall"}:
            local = with_image("iranmall-expo", credits, "profile", "نمایی از مجموعهٔ ایران‌مال", "Inside the Iran Mall complex")
        curated = verified_reference(place_images.get(g["id"]))
        recent = verified_reference(g.get("photo"))
        remote = curated if curated and curated["kind"] == "venue" else recent or curated
        g["image"] = local or with_fallback(remote, area_image(g, credits) or tehran_photo(credits))
        g.pop("photo", None)
        g.pop("match", None)
    by_id = {g["id"]: g for g in galleries}
    posters = load("event_images.json")
    for e in events:
        place = by_id.get(e["gallery_id"])
        urls = [e["source_url"], *e["also_sources"]]
        fallback = place["image"] if place else category_photo(e["domain"], e["disciplines"], credits)
        poster = next((p for url in urls if (p := posters.get(url + "#" + (e["title_fa"] or "")) or posters.get(url))), None)
        if poster:
            # The image the event's own page shows, credited and linked back to that page.
            image = {"src": poster["file"], "credit": poster.get("credit", "Gallery Info (galleryinfo.ir)"), "page": poster.get("page", e["source_url"]),
                     "kind": "event", "label_fa": poster.get("label_fa", "تصویر نمایشگاه"), "label_en": poster.get("label_en", "Exhibition image")}
            e["image"] = with_fallback(image, fallback)
            continue
        source = next((p for url in urls if (p := source_images.get(source_key(url)))), None)
        e["image"] = with_fallback(source, fallback)
    news = load("news.json")["news"]
    for n in news:
        n["image"] = with_image(n.get("image"), credits) or tehran_photo(credits)
    news.sort(key=lambda n: n["date"], reverse=True)
    # Design and architecture calls lead; then by deadline.
    opportunities = load("opportunities.json")["opportunities"]
    for o in opportunities:
        o["image"] = category_photo(o["domain"], o["disciplines"], credits)
    design = {d["slug"] for d in load("taxonomy.json")["disciplines"] if d["domain"] == "design"}
    for o in opportunities:
        o["design_part"] = o["domain"] == "design" or bool(design & set(o["disciplines"]))
    opportunities.sort(key=lambda o: (o["domain"] != "design", not o["design_part"], o["deadline"] or "9"))
    taxonomy = load("taxonomy.json")
    watch = load("watchlist.json")["items"]
    sources = sorted({e["source_url"] for e in events})
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "domains": taxonomy["domains"],
        "disciplines": taxonomy["disciplines"],
        "events": events,
        "event_aliases": {alias: target for alias, target in event_aliases.items() if alias not in events_by_id},
        "galleries": galleries,
        "news": news,
        "opportunities": opportunities,
        "map": load("map.json"),
        "festivals": load("festivals.json")["festivals"],
        "experience_pages": load("experience_pages.json")["pages"],
        "watchlist": [w for w in watch if w["status"] != "ended" and w.get("show", True)],
        "sources": sources,
    }


def main():
    doc = build_document()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("exported %d events, %d watchlist items -> %s" % (len(doc["events"]), len(doc["watchlist"]), OUT))


if __name__ == "__main__":
    main()
