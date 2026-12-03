#!/bin/sh
# Refresh everything that can be read from public pages, then rebuild app/data/app-data.json.
# Not covered: Instagram posts (experiences hand-checked by the owner), news, contests and festivals.
# Usage: sh agent/refresh.sh            (run from the repo root; takes about 20 minutes, the scrapers wait between requests)
set -e
cd "$(dirname "$0")/.."
TODAY=$(date +%F)
python3 agent/scrape_galleryinfo.py --today "$TODAY" --out data/seed/scraped_galleryinfo.json
python3 agent/scrape_tiwall.py --today "$TODAY" --out data/seed/scraped_tiwall.json
python3 agent/scrape_experiences.py --today "$TODAY" --out data/seed/scraped_experiences.json
python3 agent/build_week.py
python3 agent/build_experiences.py --today "$TODAY"
python3 agent/run.py normalize data/seed/extracted_*.json --out data/seed/events.json
python3 agent/export_app.py
python3 -m unittest discover -s tests
