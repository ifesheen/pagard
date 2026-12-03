"""Download the poster image Gallery Info shows for each current exhibition.

  python3 agent/fetch_event_images.py

Reads   data/seed/scraped_galleryinfo.json
Writes  app/media/events/gi-<id>.jpg (resized to 720 px wide) and data/seed/event_images.json

Each file is the image the event page itself shows, credited in the app to Gallery Info and the gallery,
with a link back to the event page. Rights stay with the artists and galleries: ask Gallery Info and the
galleries for permission before a public release.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "app", "media", "events")
UA = {"User-Agent": "Mozilla/5.0 (Pagard research; contact via the project owner)"}


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(ROOT, "data", "seed", "scraped_galleryinfo.json"), encoding="utf-8") as f:
        events = json.load(f)["events"]
    path = os.path.join(ROOT, "data", "seed", "event_images.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    mapping = {k: v for k, v in old.items() if "galleryinfo.ir" not in k}  # keep hand-added images from other sources
    for e in events:
        gid = e["gi_id"]
        dest = os.path.join(OUT, "gi-%d.jpg" % gid)
        if not os.path.exists(dest):
            ok = False
            for name in ("Event_%d_Big.jpg", "Event_%d.jpg"):
                url = "https://galleryinfo.ir/Images/Events/" + name % gid
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                        data = r.read()
                    if len(data) < 2000:
                        continue
                    tmp = dest + ".tmp"
                    with open(tmp, "wb") as f:
                        f.write(data)
                    subprocess.run(["sips", "-Z", "720", "-s", "formatOptions", "70", tmp, "--out", dest],
                                   check=True, capture_output=True)
                    os.remove(tmp)
                    ok = True
                    break
                except Exception as exc:
                    print("no image", url, exc, file=sys.stderr)
            time.sleep(0.4)
            if not ok:
                continue
        mapping[e["source_url"]] = {"file": "media/events/gi-%d.jpg" % gid, "gallery": e["venue_name_fa"]}
    with open(os.path.join(ROOT, "data", "seed", "event_images.json"), "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=1)
    print("images:", len(mapping), "of", len(events))


if __name__ == "__main__":
    main()
