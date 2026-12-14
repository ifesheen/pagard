"""Command line for the data pipeline.

  python3 agent/run.py normalize data/seed/extracted_*.json --out data/seed/events.json
  python3 agent/run.py report data/seed/events.json
  python3 agent/run.py extract article.txt --url URL --published "30 مهر 1405"   (needs ANTHROPIC_API_KEY)
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
import re
import unicodedata
from urllib.parse import unquote, urlsplit

sys.path.insert(0, os.path.dirname(__file__))
import normalize as nz  # noqa: E402
import quality  # noqa: E402
from jalali import TEHRAN, to_ascii_digits  # noqa: E402


def source_key(url):
    parts = urlsplit(url or "")
    return (parts.hostname or "").removeprefix("www.") + unquote(parts.path).rstrip("/")


def comparable(value):
    value = "".join(c for c in unicodedata.normalize("NFC", value or "") if not unicodedata.combining(c))
    # هٔ and ه‌ی are two spellings of the same Persian ezafe.
    value = re.sub(r"(?<=ه)‌ی(?=\W|$)", "", value)
    return quality.key_text(to_ascii_digits(value)).replace(" ", "")


def program_key(record):
    title = re.sub(r"^(نمایشگاه|نمایش|کنسرت)\s+", "", record.get("title_fa") or "")
    return comparable(title), comparable(record.get("venue_name"))


def event_day(value):
    return datetime.fromisoformat(value).astimezone(TEHRAN).date() if value else None


def same_run(a, b):
    sa, sb = event_day(a["starts_at"]), event_day(b["starts_at"])
    ea, eb = event_day(a["ends_at"]), event_day(b["ends_at"])
    return abs((sa - sb).days) <= 1 if sa and sb else ea and eb and abs((ea - eb).days) <= 7


def merge_automatic(items, automated):
    for incoming in automated:
        fresh = incoming["record"]
        source = source_key(fresh["source_url"])
        match = next((item for item in items if same_run(item["record"], fresh) and (
            source == source_key(item["record"]["source_url"])
            or program_key(item["record"]) == program_key(fresh))), None)
        if match is None:
            items.append(incoming)
            continue
        record = match["record"]
        if incoming["dedupe_key"] != match["dedupe_key"]:
            match.setdefault("alias_keys", []).append(incoming["dedupe_key"])
        same_source = source == source_key(record["source_url"])
        if not same_source and fresh["source_url"] not in record["also_sources"]:
            record["also_sources"].append(fresh["source_url"])
        if ((fresh["source_tier"] == 1 or (same_source and not match["corroborations"]))
                and (not record["starts_at"] or fresh["ends_at"] >= record["starts_at"])):
            record["ends_at"] = fresh["ends_at"]
        for field in ("starts_at", "venue_address", "daily_hours", "participants"):
            if not record[field] and fresh.get(field):
                record[field] = fresh[field]


def run_normalize(paths, now):
    items, automated, seen = [], [], {}
    for path in paths:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        for raw in doc["events"]:
            raw.setdefault("source_url", doc["source_url"])
            raw.setdefault("source_tier", 3)
            record, problems = nz.normalize(raw, doc["context_year"], now)
            # Missing start dates are expected when a roundup only says "until ...".
            problems = [p for p in problems if p != "no usable date"] \
                if (record["starts_at"] or record["ends_at"]) else problems
            if raw.get("conflict"):
                problems.append("sources disagree, see notes")
            score = quality.confidence(
                record, raw.get("corroborations", 0),
                [p for p in problems if not p.startswith("venue has no Persian")])
            key = quality.dedupe_key(record)
            weekly = doc.get("weekly_automatic", False)
            if weekly:
                key = "weekly|" + source_key(record["source_url"]) + "|" + (raw.get("date_start_iso") or "")
            dup_of = seen.get(key)
            if not weekly:
                seen.setdefault(key, len(items))
            (automated if weekly else items).append({
                "record": record, "problems": problems, "confidence": score,
                "review": quality.review_state(score), "dedupe_key": key,
                "duplicate_of": dup_of, "source_published": doc.get("source_published"),
                "corroborations": raw.get("corroborations", 0),
            })
    merge_automatic(items, automated)
    for item in items:
        record = item["record"]
        start = datetime.fromisoformat(record["starts_at"]) if record["starts_at"] else None
        end = datetime.fromisoformat(record["ends_at"]) if record["ends_at"] else None
        record["status"] = nz.derive_status(start, end, now)
    return items


def run_report(items):
    total = len(items)
    by_domain, by_review, live = {}, {}, 0
    for it in items:
        r = it["record"]
        by_domain[r["domain"]] = by_domain.get(r["domain"], 0) + 1
        by_review[it["review"]] = by_review.get(it["review"], 0) + 1
        live += r["status"] == "live"
    fields = ["starts_at", "ends_at", "daily_hours", "venue_address", "participants"]
    live_by_domain = {}
    for it in items:
        if it["record"]["status"] == "live":
            d = it["record"]["domain"]
            live_by_domain[d] = live_by_domain.get(d, 0) + 1
    lines = ["events: %d (live now: %d)" % (total, live), "by domain: %s" % by_domain,
             "live by domain: %s" % live_by_domain,
             "by review state: %s" % by_review,
             "duplicates: %d" % sum(1 for i in items if i["duplicate_of"] is not None)]
    for f in fields:
        have = sum(1 for i in items if i["record"].get(f))
        lines.append("field %-14s %d/%d" % (f, have, total))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("normalize")
    n.add_argument("inputs", nargs="+")
    n.add_argument("--out", required=True)
    n.add_argument("--now", help="ISO time for status; default is the current time")
    r = sub.add_parser("report")
    r.add_argument("input")
    e = sub.add_parser("extract")
    e.add_argument("text_file")
    e.add_argument("--url", required=True)
    e.add_argument("--published")
    e.add_argument("--out")
    args = ap.parse_args()

    if args.cmd == "normalize":
        now = datetime.fromisoformat(args.now) if args.now else datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        items = run_normalize(args.inputs, now)
        # Records without any title cannot be inserted (schema check), so they wait elsewhere.
        titled = [i for i in items if "no title" not in i["problems"]]
        incomplete = [i for i in items if "no title" in i["problems"]]
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(titled, f, ensure_ascii=False, indent=2)
        inc_path = os.path.join(os.path.dirname(args.out) or ".", "incomplete.json")
        with open(inc_path, "w", encoding="utf-8") as f:
            json.dump(incomplete, f, ensure_ascii=False, indent=2)
        print(run_report(titled))
        print("incomplete (no title, kept in incomplete.json): %d" % len(incomplete))
    elif args.cmd == "report":
        with open(args.input, encoding="utf-8") as f:
            print(run_report(json.load(f)))
    else:
        import extract
        with open(args.text_file, encoding="utf-8") as f:
            events = extract.extract(f.read(), args.url, args.published)
        out = json.dumps({"source_url": args.url, "source_published": args.published,
                          "context_year": None, "events": events}, ensure_ascii=False, indent=2)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(out)
        print(out)


if __name__ == "__main__":
    main()
