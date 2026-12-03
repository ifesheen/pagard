"""Turn raw LLM extractions (Persian date strings, free-text hours) into canonical records."""
import re
from datetime import date, datetime, timezone

import jalali

# 0 = Saturday ... 6 = Friday, matching event.closed_weekdays in the schema.
WEEKDAYS = {"شنبه": 0, "یکشنبه": 1, "دوشنبه": 2, "سه شنبه": 3, "چهارشنبه": 4,
            "پنج شنبه": 5, "پنجشنبه": 5, "جمعه": 6}

# discipline slug -> domain. New disciplines are added here and in the discipline table.
DOMAINS = {
    "graphic_design": "design", "typography": "design", "illustration": "design", "motion": "design",
    "product_design": "design", "furniture_design": "design", "lighting_design": "design",
    "interior_design": "design", "architecture": "design", "urban_landscape": "design",
    "fashion": "design", "textile": "design", "jewelry": "design", "ceramics_craft": "design",
    "ux_digital": "design", "game_design": "design", "exhibition_design": "design",
    "painting": "visual_art", "sculpture": "visual_art", "calligraphy": "visual_art",
    "drawing": "visual_art", "printmaking": "visual_art", "installation": "visual_art",
    "photography": "visual_art",
    "pottery": "experience", "cooking": "experience", "art_workshop": "experience", "craft_workshop": "experience",
    "games_play": "experience", "city_outing": "experience", "performing_class": "experience", "talk_course": "experience",
    "persian_classical": "music", "orchestral": "music", "contemporary_music": "music", "pop": "music",
    "drama": "theater", "puppetry": "theater", "staged_reading": "theater", "dance_performance": "theater",
}

_ARABIC_FIXES = str.maketrans({"ي": "ی", "ك": "ک", "ۀ": "ه", "ة": "ه"})


def fix_letters(text):
    """Display-safe fix: Arabic ي/ك to Persian ی/ک, keeping half-spaces (ZWNJ)."""
    return text.translate(_ARABIC_FIXES).strip() if text else text


def clean(text):
    """Normalise Persian text for comparison: Persian letters, no ZWNJ, collapsed spaces."""
    if text is None:
        return None
    t = text.translate(_ARABIC_FIXES).replace("‌", " ").replace("‏", "")
    return re.sub(r"\s+", " ", t).strip()


def weekday_index(name):
    return WEEKDAYS.get(clean(name))


def parse_hours(text):
    """'16:00–19:00' or '۱۶ تا ۱۹' -> {'from': '16:00', 'to': '19:00'} or None."""
    if not text:
        return None
    t = jalali.to_ascii_digits(text)
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(?:-|–|—|تا|to)\s*(\d{1,2})(?::(\d{2}))?", t)
    if not m:
        return None
    h1, m1, h2, m2 = m.group(1), m.group(2) or "00", m.group(3), m.group(4) or "00"
    if int(h1) > 23 or int(h2) > 24:
        return None
    return {"from": "%02d:%s" % (int(h1), m1), "to": "%02d:%s" % (int(h2), m2)}


def derive_status(starts_at, ends_at, now):
    if ends_at and now > ends_at:
        return "ended"
    if starts_at and now < starts_at:
        return "scheduled"
    return "live"


def normalize(raw, context_year, now=None):
    """Return (record, problems). `problems` lists anything a reviewer must look at."""
    now = now or datetime.now(timezone.utc)
    problems = []

    def safe_date(field):
        iso = raw.get(field + "_iso")  # sources that print Gregorian dates
        if iso:
            try:
                return date.fromisoformat(iso)
            except ValueError:
                return None
        try:
            return jalali.parse_persian_date(raw.get(field) or "", context_year)
        except ValueError:
            return None  # reported below as an unparsed date

    start_d = safe_date("date_start")
    end_d = safe_date("date_end")
    precision = "day"
    if raw.get("date_month"):
        # Programmes that only say "in Aban": the run covers the whole month, flagged as such.
        m = jalali.MONTHS.get(clean(raw["date_month"]))
        if m:
            start_d = jalali.jalali_to_date(context_year, m, 1)
            end_d = jalali.jalali_to_date(context_year, m, jalali.month_length(context_year, m))
            precision = "month"
        else:
            problems.append("unparsed date_month: %r" % raw["date_month"])
    if (raw.get("date_start") or raw.get("date_start_iso")) and not start_d:
        problems.append("unparsed date_start: %r" % (raw.get("date_start") or raw.get("date_start_iso")))
    if (raw.get("date_end") or raw.get("date_end_iso")) and not end_d:
        problems.append("unparsed date_end: %r" % (raw.get("date_end") or raw.get("date_end_iso")))
    if not start_d and not end_d:
        problems.append("no usable date")

    hours = parse_hours(raw.get("hours"))
    if raw.get("hours") and not hours:
        problems.append("unparsed hours: %r" % raw["hours"])

    closed = []
    for name in raw.get("closed_days") or []:
        idx = weekday_index(name)
        if idx is None:
            problems.append("unknown weekday: %r" % name)
        else:
            closed.append(idx)

    start_time = raw.get("start_time")
    starts_at = jalali.tehran_dt(start_d, start_time or (hours or {}).get("from", "00:00")) if start_d else None
    ends_at = jalali.tehran_dt(end_d, (hours or {}).get("to", "23:59")) if end_d else None
    if starts_at and ends_at and ends_at < starts_at:
        problems.append("ends before it starts")

    opening_at = None
    if raw.get("opening_date"):
        od = jalali.parse_persian_date(raw["opening_date"], context_year)
        if od:
            opening_at = jalali.tehran_dt(od, (hours or {}).get("from", "18:00"))

    disciplines = list(raw.get("disciplines") or [])
    for d in disciplines:
        if d not in DOMAINS:
            problems.append("unknown discipline: %r" % d)
    # A source that only says "exhibition" or "concert" still tells us the domain; it just names no discipline.
    hint = raw.get("domain_hint")
    if not disciplines and not hint:
        problems.append("discipline not stated")
    domains = sorted({DOMAINS[d] for d in disciplines if d in DOMAINS})
    domain = "design" if "design" in domains else (domains[0] if domains else (hint or "unknown"))

    venue_name = raw.get("venue_name_fa") or raw.get("venue_name_en")
    if not raw.get("title_fa"):
        problems.append("no Persian title yet" if raw.get("title_en") else "no title")
    if not venue_name:
        if not raw.get("organizer"):  # an organiser's post may name no venue; the organiser is then the source of "where"
            problems.append("no venue")
    elif not raw.get("venue_name_fa"):
        problems.append("venue has no Persian name yet")
    if not raw.get("source_url"):
        problems.append("no source_url")

    record = {
        "type": raw.get("type", "exhibition"),
        "title_fa": fix_letters(raw.get("title_fa")),
        "title_en": raw.get("title_en"),
        "starts_at": starts_at.isoformat() if starts_at else None,
        "ends_at": ends_at.isoformat() if ends_at else None,
        "opening_at": opening_at.isoformat() if opening_at else None,
        "daily_hours": hours,
        "closed_weekdays": sorted(closed),
        "venue_name": venue_name,
        "venue_name_fa": raw.get("venue_name_fa"),
        "venue_name_en": raw.get("venue_name_en"),
        "venue_address": raw.get("venue_address"),
        "disciplines": disciplines,
        "domain": domain,
        "participants": raw.get("participants") or [],
        "organizer": raw.get("organizer"),
        "price": raw.get("price", "unknown"),
        "source_url": raw.get("source_url"),
        "also_sources": raw.get("also_sources") or [],
        "source_tier": raw.get("source_tier", 3),
        "status": derive_status(starts_at, ends_at, now),
        "date_precision": precision,
        "start_time": start_time,
        "about_fa": raw.get("about_fa"),
        "about_en": raw.get("about_en"),
        "notes": raw.get("notes"),
    }
    return record, problems
