"""Download the image each Tiwall page shows for a workshop, course, show or concert.

  python3 agent/fetch_tiwall_images.py

Reads   app/data/app-data.json (events whose source is tiwall.com)
Writes  app/media/events/tw-<id>.jpg (720 px wide) and adds entries to data/seed/event_images.json

The image is the page's own preview image (og:image), credited in the app to Tiwall with a link back
to the page. Rights stay with the organisers: ask Tiwall and the organisers before a public release.
Instagram-sourced events have no image here; the app keeps its coloured tile for them.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrape_tiwall import get, OPENER, UA  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "app", "media", "events")


def main():
    os.makedirs(OUT, exist_ok=True)
    events = json.load(open(os.path.join(ROOT, "app", "data", "app-data.json"), encoding="utf-8"))["events"]
    path = os.path.join(ROOT, "data", "seed", "event_images.json")
    mapping = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    todo = [e for e in events if "tiwall.com" in e["source_url"] and e["source_url"] not in mapping]
    print("to fetch:", len(todo))
    for e in todo:
        url = e["source_url"]
        dest = os.path.join(OUT, "tw-%s.jpg" % e["id"])
        if not os.path.exists(dest):
            page = get(url)
            m = page and re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page)
            if not m:
                m = page and re.search(r'<meta[^>]+content="([^"]+)"[^>]+property="og:image"', page)
            if not m:
                continue
            try:
                req = urllib.request.Request(m.group(1), headers=UA)
                with OPENER.open(req, timeout=30) as r:
                    data = r.read()
                if len(data) < 3000:
                    continue
                tmp = dest + ".tmp"
                open(tmp, "wb").write(data)
                subprocess.run(["sips", "-Z", "720", "-s", "format", "jpeg", "-s", "formatOptions", "72", tmp, "--out", dest], check=True, capture_output=True)
                os.remove(tmp)
            except Exception as exc:
                print("no image", url, exc, file=sys.stderr)
                continue
            time.sleep(0.6)
        mapping[url] = {"file": "media/events/tw-%s.jpg" % e["id"], "credit": "Tiwall (tiwall.com)", "page": url,
                        "label_fa": "تصویر از صفحه‌ی رویداد", "label_en": "Image from the event page"}
    json.dump(mapping, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("images now:", len(mapping))


if __name__ == "__main__":
    main()
