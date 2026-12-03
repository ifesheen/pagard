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

sys.path.insert(0, os.path.dirname(__file__))
import normalize as nz  # noqa: E402
import quality  # noqa: E402


def run_normalize(paths, now):
    items, seen = [], {}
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
            dup_of = seen.get(key)
            seen.setdefault(key, len(items))
            items.append({
                "record": record, "problems": problems, "confidence": score,
                "review": quality.review_state(score), "dedupe_key": key,
                "duplicate_of": dup_of, "source_published": doc.get("source_published"),
                "corroborations": raw.get("corroborations", 0),
            })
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
