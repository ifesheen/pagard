"""Refresh verifiable public data and retain the previous snapshot when sources fail."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

import export_app
from jalali import TEHRAN, date_to_jalali
from quality import key_text
from run import run_normalize
from weekly_sources import (SameSiteRedirects, gallery_info, gusan, national_visit, niavaran_visit,
                            tiwall, tmoca_exhibitions, tmoca_visit)

SEED = Path(export_app.SEED)
APP = Path(export_app.OUT)
EVENTS = "extracted_weekly_automatic.json"
PLACES = "places_automatic.json"
VISITS = "museum_visits.json"
SNAPSHOT = APP.parent / "weekly-snapshot.json"
LIVE_SNAPSHOT = "https://ifesheen.github.io/pagard/data/weekly-snapshot.json"
SNAPSHOT_LIMIT = 12_000_000
EVENT_SOURCES = {"Gallery Info": gallery_info, "Tiwall": tiwall, "Gusan Art House": gusan,
                 "Tehran Museum of Contemporary Art exhibitions": tmoca_exhibitions}
MUSEUM_SOURCES = {"tmoca": tmoca_visit, "national-museum": national_visit, "niavaran-complex": niavaran_visit}


def load(name, fallback):
    path = SEED / name
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else fallback


def save(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as handle:
        handle.write(text)
    temporary = Path(handle.name)
    temporary.chmod(0o644)
    temporary.replace(path)
    return True


def event_key(row):
    return row["source_url"], row.get("date_start_iso") or ""


def scheduled_week(today):
    return (today - timedelta(days=(today.weekday() - 3) % 7)).isoformat()


def combine(data, new_places, new_visits, today):
    existing = load(EVENTS, {"events": []})
    merged = {event_key(e): e for e in existing["events"]}
    for row in data:
        key = event_key(row)
        previous_photo = merged.get(key, {}).get("photo")
        merged[key] = {**row, "photo": previous_photo} if previous_photo and "photo" not in row else row
    old_places = {p["id"]: p for p in load(PLACES, {"places": []})["places"]}
    for row in new_places:
        old = old_places.get(row["id"], {})
        current = {**old, **{k: v for k, v in row.items() if v is not None}}
        current["sources"] = sorted(set(old.get("sources", []) + row["sources"]))
        old_places[row["id"]] = current
    visits = load(VISITS, {})
    visits.update(new_visits)
    automatic = {"weekly_automatic": True, "source_url": None, "context_year": date_to_jalali(today)[0],
                 "source_published": None, "events": list(merged.values())}
    if "scheduled_week" in existing:
        automatic["scheduled_week"] = existing["scheduled_week"]
    return [
        (EVENTS, automatic),
        (PLACES, {"places": list(old_places.values())}),
        (VISITS, visits),
    ]


def collect(today, limit, *, museums_only=False):
    events, places, visits = [], [], {}
    with ThreadPoolExecutor(max_workers=7) as workers:
        requests = [(pid, True, workers.submit(fn, today)) for pid, fn in MUSEUM_SOURCES.items()]
        if not museums_only:
            original = load("galleries.json", {})["galleries"]
            catalog = {key_text(row["name_fa"]): row for row in export_app.merge_places(original)}
            requests += [(name, False, workers.submit(fn, today, catalog, limit)) for name, fn in EVENT_SOURCES.items()]
        for label, museum, future in requests:
            try:
                result = future.result()
            except (OSError, ValueError, TypeError, KeyError, IndexError, StopIteration) as error:
                print(f"::warning::{label}: {error}")
                continue
            if museum:
                visits[label] = result
                print(f"{label}: visitor information verified from {result['source']}")
            else:
                print(f"{label}: {len(result)} upcoming or ongoing events")
                for event, place in result:
                    events.append(event)
                    if place:
                        places.append(place)
    return events, places, visits


def validate(doc, previous):
    place_ids = {row["id"] for row in doc["galleries"]}
    event_ids = {row["id"] for row in doc["events"]}
    if len(place_ids) != len(doc["galleries"]) or len(event_ids) != len(doc["events"]):
        raise ValueError("The export contains duplicate IDs")
    if not {p["id"] for p in previous["galleries"] if p["kind"] == "museum"} <= place_ids:
        raise ValueError("The export lost a museum")
    aliases = doc.get("event_aliases", {})
    if not set(aliases.values()) <= event_ids:
        raise ValueError("An event alias has no destination")
    if not {e["id"] for e in previous["events"]} <= event_ids | set(aliases):
        raise ValueError("The export changed existing event IDs")
    previous_dates = {e["id"]: (e["starts_at"], e["ends_at"]) for e in previous["events"]}
    for event in doc["events"]:
        if event["gallery_id"] and event["gallery_id"] not in place_ids:
            raise ValueError(f'The export lost a venue for {event["id"]}')
        start, end = event["starts_at"], event["ends_at"]
        if previous_dates.get(event["id"]) != (start, end) and start and end and start > end:
            raise ValueError(f'The end date precedes the start date for {event["id"]}')
    for collection in ("events", "galleries", "news", "opportunities"):
        for item in doc[collection]:
            photo = item["image"]
            if not photo:
                raise ValueError(f'Missing photo for {collection}/{item["id"]}')
            while photo:
                src = photo["src"]
                if src.startswith("media/"):
                    if not (APP.parent.parent / src).is_file():
                        raise ValueError(f"Missing bundled image {src}")
                elif not export_app.verified_reference(photo) or not photo.get("fallback"):
                    raise ValueError(f"Invalid source image or missing fallback: {src}")
                photo = photo.get("fallback")


def render_and_save(overrides, generated_at, now):
    previous = json.loads(APP.read_text(encoding="utf-8"))
    with TemporaryDirectory() as tmp:
        automatic = Path(tmp) / EVENTS
        save(automatic, overrides[EVENTS])
        curated = sorted(path for path in SEED.glob("extracted_*.json") if path.name != EVENTS)
        normalized = run_normalize([*curated, automatic], now)
    normalized = [row for row in normalized if "no title" not in row["problems"]]
    doc = export_app.build_document({**overrides, "events.json": normalized})
    doc["generated_at"] = generated_at
    validate(doc, previous)
    snapshot = {"version": 1, "generated_at": generated_at, "data": overrides}
    for name, value in overrides.items():
        save(SEED / name, value)
    save(SEED / "events.json", normalized)
    save(SNAPSHOT, snapshot)
    save(APP, doc)
    print(f"Prepared {len(doc['events'])} event records and {len(doc['galleries'])} places.")


def https_url(url):
    parts = urlsplit(url)
    return parts.scheme == "https" and bool(parts.hostname) and not parts.username and not parts.password


def validate_snapshot(snapshot):
    if snapshot.get("version") != 1 or not datetime.fromisoformat(snapshot["generated_at"]).tzinfo:
        raise ValueError("Invalid snapshot version or timestamp")
    data = snapshot["data"]
    if set(data) != {EVENTS, PLACES, VISITS} or data[EVENTS].get("weekly_automatic") is not True:
        raise ValueError("Invalid snapshot sections")
    if not all(https_url(e["source_url"]) and e.get("title_fa") for e in data[EVENTS]["events"]):
        raise ValueError("Invalid event source in published snapshot")
    if not all(https_url(source) for p in data[PLACES]["places"] for source in p["sources"]):
        raise ValueError("Invalid place source in published snapshot")
    if not all(pid in MUSEUM_SOURCES and https_url(v["source"]) for pid, v in data[VISITS].items()):
        raise ValueError("Invalid museum source in published snapshot")


def restore(now):
    request = Request(f"{LIVE_SNAPSHOT}?v={now:%Y%m%d%H%M%S%f}",
                      headers={"Accept": "application/json", "Cache-Control": "no-cache"})
    try:
        with build_opener(SameSiteRedirects()).open(request, timeout=20) as response:
            data = response.read(SNAPSHOT_LIMIT + 1)
    except HTTPError as error:
        if error.code == 404:
            print("No previous weekly snapshot published; using the checked-in data.")
            return
        raise
    if len(data) > SNAPSHOT_LIMIT:
        raise ValueError("The published snapshot exceeds the size limit")
    snapshot = json.loads(data)
    validate_snapshot(snapshot)
    # Older snapshots could contain derived images from the public export.
    for place in snapshot["data"][PLACES]["places"]:
        place.pop("image", None)
    render_and_save(snapshot["data"], snapshot["generated_at"], now)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fetch and report without writing data")
    parser.add_argument("--limit", type=int, help="Limit detail pages per listing in a dry run")
    parser.add_argument("--restore", action="store_true", help="Restore the last published Pages snapshot")
    parser.add_argument("--museums-only", action="store_true", help="Only check museum visitor information")
    parser.add_argument("--scheduled", action="store_true", help="Skip a week already refreshed and published by a schedule")
    args = parser.parse_args()
    if args.limit is not None and (not args.check or args.limit < 1):
        parser.error("--limit requires --check and a positive value")
    if args.scheduled and (args.check or args.restore or args.museums_only):
        parser.error("--scheduled requires a full data refresh")
    now = datetime.now(TEHRAN)
    if args.restore:
        restore(now)
        return
    today = now.date()
    week = scheduled_week(today)
    if args.scheduled and load(EVENTS, {}).get("scheduled_week") == week:
        print(f"Scheduled event data for the week of {week} was already published.")
        if output := os.environ.get("GITHUB_OUTPUT"):
            with open(output, "a", encoding="utf-8") as file:
                file.write("skip_deploy=true\n")
        return
    events, places, visits = collect(today, args.limit, museums_only=args.museums_only)
    if args.scheduled and not events:
        raise SystemExit("No usable event data. The next scheduled attempt can retry.")
    if not events and not visits:
        raise SystemExit("No usable source data. The previous snapshot was kept.")
    if args.check:
        return
    overrides = dict(combine(events, places, visits, today))
    if args.scheduled:
        overrides[EVENTS]["scheduled_week"] = week
    if all(load(name, None) == value for name, value in overrides.items()):
        print("Verified sources; no data changes.")
        return
    generated_at = now.isoformat(timespec="seconds")
    validate_snapshot({"version": 1, "generated_at": generated_at, "data": overrides})
    render_and_save(overrides, generated_at, now)


if __name__ == "__main__":
    main()
