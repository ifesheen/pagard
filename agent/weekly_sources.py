"""Read public programmes, venue information and publisher-hosted image references."""

import html
import http.cookiejar
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date, datetime, timedelta

from build_experiences import category
from build_week import area_from_address, is_tehran, place_id_gi
from jalali import TEHRAN, date_to_jalali, jalali_to_date, parse_persian_date, to_ascii_digits
from listing_photos import event_photo, gallery_profile, tiwall_venue_photos
from quality import key_text
from scrape_galleryinfo import parse_event, text_lines
from scrape_tiwall import parse_show

UA = "Pagard/1.0 (+https://ifesheen.github.io/pagard/)"
GALLERY_INFO = "https://galleryinfo.ir/"
TIWALL = "https://www.tiwall.com/"
GUSAN = "https://gusanarthouse.com/exhibitions/"
TMOCA = "https://tmoca.com/"
NATIONAL_MUSEUM = "https://www.irannationalmuseum.ir/fa/"
NIAVARAN = "https://niavaranmu.ir/"
HERITAGE_NEWS = "https://www.chtn.ir/"


def hostname(url):
    return (urllib.parse.urlsplit(url).hostname or "").removeprefix("www.")


class SameSiteRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != "https" or hostname(req.full_url) != hostname(newurl):
            raise ValueError(f"Unexpected redirect from {req.full_url}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class PublicSite:
    def __init__(self, base):
        self.base = base
        self.opener = urllib.request.build_opener(
            SameSiteRedirects(), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self.last_request = 0
        self.delay = 0.5
        self.robots = urllib.robotparser.RobotFileParser()
        try:
            rules = self._read(urllib.parse.urljoin(base, "/robots.txt"))
        except urllib.error.HTTPError as error:
            if error.code not in (404, 410):
                raise
            rules = "User-agent: *\nAllow: /"
        self.robots.parse(rules.splitlines())
        self.delay = max(self.delay, self.robots.crawl_delay(UA) or 0)

    def _read(self, url):
        wait = self.delay - (time.monotonic() - self.last_request)
        if wait > 0:
            time.sleep(wait)
        self.last_request = time.monotonic()
        request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,text/plain"})
        with self.opener.open(request, timeout=12) as result:
            body = result.read(2_500_001)
            if len(body) > 2_500_000:
                raise ValueError(f"Response too large from {url}")
            return body.decode(result.headers.get_content_charset() or "utf-8-sig")

    def get(self, url):
        if (urllib.parse.urlsplit(url).scheme != "https" or hostname(url) != hostname(self.base)
                or not self.robots.can_fetch(UA, url)):
            raise ValueError(f"Source does not allow fetching {url}")
        return self._read(url)


def calendar_window(start, end, today, horizon=45, duration=366):
    try:
        start = date.fromisoformat(start) if start else None
        end = date.fromisoformat(end)
    except (TypeError, ValueError):
        return False
    return end >= today and (not start or (start <= min(end, today + timedelta(days=horizon))
                                           and (end - start).days <= duration))


def place(pid, name, kind, address, source, geo=None):
    return {"id": pid, "name_fa": name, "name_en": None, "kind": kind,
            "area_fa": area_from_address(address), "address": address or None,
            "geo": geo, "sources": [source], "match": []}


def event(title, venue, address, domain, start, end, url, *, tier=2, disciplines=(), participants=()):
    return {"title_fa": title, "type": {"visual_art": "exhibition", "experience": "workshop"}.get(domain, "other"),
            "domain_hint": domain, "disciplines": list(disciplines), "participants": list(participants),
            "venue_name_fa": venue, "venue_address": address or None,
            "date_start_iso": start, "date_end_iso": end, "source_url": url, "source_tier": tier}


def detail_pages(site, candidates, convert):
    parsed = 0
    errors = 0
    consecutive_errors = 0
    results = []
    for candidate in candidates:
        url = candidate[1]
        try:
            result = convert(site.get(url), *candidate)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
            print(f"Could not read {url}: {error}")
            errors += 1
            consecutive_errors += 1
            if consecutive_errors == 5:
                break
            continue
        if result is not None:
            parsed += 1
            results.extend(result)
        consecutive_errors = 0
    if not parsed:
        raise ValueError(f"No valid detail pages ({len(candidates)} candidates, {errors} errors)")
    return results


def gallery_info(today, catalog, limit=None):
    site = PublicSite(GALLERY_INFO)
    ids = list(dict.fromkeys(re.findall(r"\bEvent/fa/(\d+)", site.get(GALLERY_INFO))))
    if not ids:
        raise ValueError("Gallery Info listing contains no event links")

    def convert(page, _kind, url):
        row = parse_event(page, url)
        if not row or not row["title_fa"] or not row["venue_name_fa"]:
            return None
        if key_text(row["city"]) not in ("تهران", "tehran"):
            return []
        start, end = row["date_start_iso"], row["date_end_iso"]
        if not calendar_window(start, end, today):
            return []
        name, address = row["venue_name_fa"], row["venue_address"]
        gid = place_id_gi(row.get("gallery_url"))
        venue = known_place(catalog, name)
        record = event(row["title_fa"], name, address, "visual_art", start, end, url,
                       disciplines=row["disciplines"],
                       participants=[row["performer"]] if row["performer"] and "انفرادی" in row["kind"] else [])
        if row.get("hours"):
            record["hours"] = row["hours"]
        record["closed_days"] = row["closed_days"]
        photo = event_photo(page, url)
        if photo:
            record["photo"] = photo
        geo = None
        if row["lat"] and row["lon"] and 35.4 <= row["lat"] <= 35.95 and 51.05 <= row["lon"] <= 51.75:
            geo = {"lat": row["lat"], "lon": row["lon"], "precision": "exact", "via": "Gallery Info"}
        card = place(venue["id"] if venue else gid, name, venue["kind"] if venue else "gallery",
                     address, row["gallery_url"] if gid else url, geo) if gid or venue else None
        if card and gid:
            photo = gallery_profile(page, row["gallery_url"])
            if photo:
                card["photo"] = photo
        return [(record, card)]

    return detail_pages(site, [(None, f"{GALLERY_INFO}Event/fa/{gid}") for gid in ids[:limit]], convert)


def known_place(catalog, name):
    key = key_text(re.split(r"\s+-\s+", name, maxsplit=1)[0])
    return catalog.get(key)


def tiwall_cards(listing):
    cards = re.findall(r"<a\b[^>]*class=['\"][^'\"]*\bitem-page\b[^'\"]*['\"][^>]*"
                       r"href=['\"]/p/([a-zA-Z0-9._-]+)['\"][^>]*>(.*?)</a>", listing, re.S)
    for slug, contents in cards:
        venue = re.search(r"fa-map-marker-alt[^>]*></span>\s*([^<]+)", contents)
        yield slug, html.unescape(venue.group(1)).strip() if venue else ""


def tiwall(today, catalog, limit=None):
    site = PublicSite(TIWALL)
    updates = []
    successful = 0
    for name, domain in (("theater", "theater"), ("music", "music"), ("general", "experience")):
        try:
            listing = site.get(f"{TIWALL}showcase?filters=s:{name}")
            cards = list(tiwall_cards(listing))
            if not cards:
                raise ValueError("Listing contains no event cards")
            venue_photos = {key_text(name): photo for name, photo in tiwall_venue_photos(listing)}
            plausible = [slug for slug, venue in cards if not venue or is_tehran(venue, "")]
            # Use page order, skipping cards already identified as out of town.
            updates.extend(detail_pages(site, [(domain, f"{TIWALL}p/{slug}") for slug in plausible[:limit]],
                                        lambda p, d, u: tiwall_event(p, d, u, today, catalog, venue_photos)))
            successful += 1
        except (OSError, ValueError) as error:
            print(f"Tiwall {name}: {error}")
    if not successful:
        raise ValueError("None of the Tiwall programmes could be read")
    return updates


def tiwall_event(page, domain, url, today, catalog, venue_photos=None):
    row = parse_show(page, url, domain)
    if not row or not row["title_fa"]:
        return None
    start, end = row["date_start_iso"], row["date_end_iso"]
    title, name, address = row["title_fa"], row["venue_name_fa"], row["venue_address"]
    venue = known_place(catalog, name)
    if (not name or name == "تهران" or not is_tehran(name, address)
            or not (venue or re.search(r"(?:^|[\s،,])تهران(?:$|[\s،,])", address))):
        return []
    if not calendar_window(start, end, today, duration=366 if domain == "experience" else 120):
        return []
    if domain == "experience" and ("آنلاین" in title or not title.startswith(("کارگاه", "دوره", "مدرسه", "آموزش", "آکادمی"))):
        return []
    disciplines = category(title) if domain == "experience" else ["drama"] if domain == "theater" else []
    record = event(title, name, address, domain, start, end, url, disciplines=disciplines,
                   participants=[row["performer"]] if row["performer"] else [])
    photo = event_photo(page, url)
    if photo:
        record["photo"] = photo
    card = None
    base_name = re.split(r"\s+-\s+", name, maxsplit=1)[0]
    if venue_photos is not None and not venue_photos:
        venue_photos.update((key_text(label), image) for label, image in tiwall_venue_photos(page))
    profile = (venue_photos or {}).get(key_text(base_name))
    if not venue:
        card = place("tw-" + re.sub(r"\s+", "-", base_name), base_name,
                     "center" if domain == "experience" else "hall", address, url)
    elif profile:
        card = place(venue["id"], venue["name_fa"], venue["kind"], address, profile["page"])
    if card and profile:
        card["photo"] = profile
    return [(record, card)]


def linked_pages(page, base, path_pattern):
    links = (urllib.parse.urljoin(base, html.unescape(href))
             for href in re.findall(r"href\s*=\s*['\"]([^'\"]+)['\"]", page, flags=re.I))
    return list(dict.fromkeys(urllib.parse.urldefrag(url)[0] for url in links
                              if hostname(url) == hostname(base)
                              and re.fullmatch(path_pattern, urllib.parse.urlsplit(url).path)))


def schema(page):
    for raw in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page, re.S | re.I):
        data = json.loads(raw)
        yield from data.get("@graph", [data]) if isinstance(data, dict) else data


def gusan(today, catalog, limit=None):
    site = PublicSite(GUSAN)
    pages = linked_pages(site.get(GUSAN), GUSAN, r"/exhibitions/[^/]+/?")
    if not pages:
        raise ValueError("The gallery listing contains no exhibition links")

    def convert(page, _kind, url):
        facts = list(schema(page))
        show = next((x for x in facts if x.get("@type") == "ExhibitionEvent"), None)
        venue = next((x for x in facts if x.get("@type") == "ArtGallery"), None)
        if not show or not venue or not venue.get("address", {}).get("streetAddress"):
            return None
        start, end = show.get("startDate"), show.get("endDate")
        status = show.get("eventStatus", "").rsplit("/", 1)[-1]
        if status not in ("EventScheduled", "EventRescheduled") or not calendar_window(start, end, today):
            return []
        name, address = venue["name"], venue["address"]["streetAddress"]
        card = place("gusan", name, "gallery", address, venue["url"])
        record = event(show["name"], name, address, "visual_art", start, end, url, tier=1)
        photo = event_photo(page, url)
        if photo:
            record["photo"] = photo
        return [(record, card)]

    return detail_pages(site, [(None, url) for url in pages[:limit]], convert)


def tmoca_exhibitions(today, catalog, limit=None):
    source = TMOCA + "category/exhibitions/current/"
    site = PublicSite(TMOCA)
    pages = linked_pages(site.get(source), source, r"/exhibitions/current/[^/]+/?")
    if not pages:
        raise ValueError("The museum's current exhibitions page contains no exhibition links")
    venue = next(row for row in catalog.values() if row["id"] == "tmoca")
    year = date_to_jalali(today)[0]
    persian_date = r"\d{1,2}\s+[\u0600-\u06ff]+?(?:\s*ماه)?(?:\s+\d{4})?"

    def convert(page, _kind, url):
        lines = text_lines(page)
        for line in lines:
            normalized = to_ascii_digits(line)
            if not ("نمایشگاه" in line and "«" in line and re.search(r"\b(?:13|14)\d{2}\b", normalized)):
                continue
            headline = re.search(r"نمایشگاه\s*«([^»]+)»", normalized)
            span = re.search(rf"از\s+(?P<start>{persian_date})\s+تا\s+(?:روز\s+)?(?P<end>{persian_date})(?=[\s،.]|$)", normalized)
            closing = re.search(rf"\bتا\s+(?:روز\s+)?(?P<end>{persian_date})\s+(?:۱۴۰۵\s+)?تمدید", normalized)
            if not headline or not (span or closing):
                continue
            end = parse_persian_date(re.sub(r"ماه\b", "", (span or closing)["end"]), year)
            start = parse_persian_date(re.sub(r"ماه\b", "", span["start"]), year) if span else None
            start, end = start.isoformat() if start else None, end.isoformat() if end else None
            if not calendar_window(start, end, today):
                return []
            record = event(headline[1], venue["name_fa"], venue.get("address"), "visual_art",
                           start, end, url, tier=1)
            photo = event_photo(page, url)
            if photo:
                record["photo"] = photo
            return [(record, None)]
        return None

    return detail_pages(site, [(None, url) for url in pages[:limit]], convert)


def published_hours(line):
    normalized = to_ascii_digits(line)
    times = re.search(r"(?<!\d)([01]?\d|2[0-3])(?::([0-5]\d))?\s*(?:صبح|ظهر|عصر|شب)?\s*(?:تا|–|-)\s*"
                      r"([01]?\d|2[0-3])(?::([0-5]\d))?(?!\d)", normalized)
    if not times:
        raise ValueError("No unambiguous operating hours")
    start = f"{int(times[1]):02d}:{times[2] or '00'}"
    end = f"{int(times[3]):02d}:{times[4] or '00'}"
    if start >= end:
        raise ValueError("The closing time needs review")
    return start, end


def tmoca_visit(today):
    url = TMOCA + "visit/"
    lines = text_lines(PublicSite(TMOCA).get(url))
    hours = lines[lines.index("ساعات بازدید") + 1]
    if not re.search(r"همه[\s‌]+روزه", hours):
        raise ValueError("The museum's schedule format changed")
    start, end = published_hours(hours)
    address = lines[lines.index("نشانی موزه") + 1]
    if not address.startswith("تهران") or len(address) > 180:
        raise ValueError("The museum's address format changed")
    return {"source": url, "visit_checked": today.isoformat(), "address": address,
            "visit_note_fa": f"ساعت اعلام‌شدهٔ موزه هر روز {start} تا {end} است. اطلاعیه‌های تعطیلی را در سایت موزه ببینید.",
            "visit_note_en": f"The museum publishes daily hours of {start}–{end}. See its website for closures."}


def national_site_visit(today):
    site = PublicSite(NATIONAL_MUSEUM)
    lines = text_lines(site.get(NATIONAL_MUSEUM))
    i = next(i for i, line in enumerate(lines) if line.startswith("ساعات بازدید"))
    weekdays, weekend = lines[i + 1:i + 3]
    if not ("شنبه" in weekdays and "چهارشنبه" in weekdays and "جمعه" in weekend):
        raise ValueError("The museum's schedule format changed")
    a, b = published_hours(weekdays)
    c, d = published_hours(weekend)
    return {"source": NATIONAL_MUSEUM, "visit_checked": today.isoformat(),
            "visit_note_fa": f"ساعت اعلام‌شدهٔ موزه شنبه تا چهارشنبه {a} تا {b} و پنجشنبه و جمعه {c} تا {d} است. وضعیت بازدید روز را از موزه بپرسید.",
            "visit_note_en": f"The museum publishes hours of {a}–{b} Saturday to Wednesday and {c}–{d} Thursday and Friday. Confirm access with the museum."}


def niavaran_site_visit(today, url):
    page = PublicSite(NIAVARAN).get(url)
    for href, block in re.findall(r"<a\s+href=['\"](/detail/\d+)['\"][^>]*>(.*?)</a>", page, re.S):
        line = " ".join(text_lines(block))
        if re.search(r"موزه\s*های این مجموعه\s+تا اطلاع ثانوی\s+تعطیل", line):
            return {"source": urllib.parse.urljoin(NIAVARAN, href), "visit_checked": today.isoformat(),
                    "visit_note_fa": "طبق اطلاعیهٔ رسمی، کاخ‌موزه‌های نیاوران تا اطلاع بعدی تعطیل‌اند.",
                    "visit_note_en": "The official notice says the Niavaran palace museums are closed until further notice."}
    raise ValueError("No current, explicit visitor notice. Kept the previous dated information.")


def heritage_visit(today, tag, subject, name_en):
    """Read recent, venue-wide visitor notices from the Ministry's news site."""
    tag_url = HERITAGE_NEWS + "tag/" + urllib.parse.quote(tag)
    site = PublicSite(HERITAGE_NEWS)
    tag_page = site.get(tag_url)
    candidates = {}
    for href, heading in re.findall(r'<h3\b[^>]*>\s*<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                                    tag_page, re.S):
        article = re.fullmatch(r"/news/(\d{4})(\d{2})(\d{2})\d+/(?:[^/?#]+)", href)
        if not article or not re.search(r"بازدید|بازگشایی|تعطیل", " ".join(text_lines(heading))):
            continue
        day = jalali_to_date(*(int(part) for part in article.groups()))
        if timedelta(0) <= today - day <= timedelta(days=45):
            candidates[href] = day
    for href in sorted(candidates, key=candidates.get, reverse=True)[:8]:
        url = urllib.parse.urljoin(HERITAGE_NEWS, urllib.parse.quote(href, safe="/%"))
        try:
            page = site.get(url)
            published = re.search(r'<meta\b[^>]*property="article:published_time"[^>]*content="([^"]+)"', page)
            if not published:
                continue
            timestamp = datetime.fromisoformat(published[1].replace("Z", "+00:00"))
            if not timestamp.tzinfo or not timedelta(0) <= today - timestamp.astimezone(TEHRAN).date() <= timedelta(days=45):
                continue
            note = heritage_visit_note(page, subject, name_en)
        except (OSError, ValueError):
            continue
        if note:
            fa, en = note
            return {"source": url, "visit_checked": today.isoformat(), "visit_note_fa": fa, "visit_note_en": en}
    raise ValueError(f"No recent visitor notice for {tag} at {tag_url}")


def heritage_visit_note(page, subject, name_en):
    heading = re.search(r"<h1\b[^>]*>(.*?)</h1>", page, re.S)
    body = re.search(r'<div\b[^>]*itemprop="articleBody"[^>]*>(.*?)</div>', page, re.S)
    paragraphs = re.findall(r"<p\b[^>]*>(.*?)</p>", body[1], re.S) if body else []
    for block in ([heading[1]] if heading else []) + paragraphs:
        line = to_ascii_digits(" ".join(" ".join(text_lines(block)).replace("‌", " ").split()))
        if re.fullmatch(rf"{subject} تا اطلاع ثانوی تعطیل (?:است|شد|شده است)[.!؟]?", line):
            return ("طبق اطلاعیهٔ میراث‌آریا، بازدید عمومی تا اطلاع بعدی امکان‌پذیر نیست.",
                    f"The Ministry's news outlet reports that {name_en} is closed to the public until further notice.")
        if re.fullmatch(rf"{subject} برای بازدید عموم(?:ی)? بازگشایی شد[.!؟]?", line):
            return ("میراث‌آریا بازگشایی برای بازدید عموم را اعلام کرده است. ساعت را از موزه بپرسید.",
                    f"The Ministry's news outlet reports that {name_en} has reopened to the public. Confirm hours with the museum.")
        hours = re.fullmatch(
            rf"(?:ساعت|ساعات) بازدید (?:از )?{subject}[\s:،]+همه روزه از ساعت "
            r"((?:[01]?\d|2[0-3])(?::[0-5]\d)? تا (?:[01]?\d|2[0-3])(?::[0-5]\d)?)(?: است)?[.!؟]?", line)
        if hours:
            start, end = published_hours(hours[1])
            return (f"ساعت بازدید اعلام‌شده در میراث‌آریا هر روز {start} تا {end} است.",
                    f"The Ministry's news outlet publishes daily hours of {start}–{end} for {name_en}.")
    return None


def first_visit(today, *sources):
    failures = []
    for source in sources:
        try:
            return source(today)
        except (OSError, ValueError, TypeError, KeyError, IndexError, StopIteration) as error:
            failures.append(str(error))
    raise ValueError("; ".join(failures))


def national_visit(today):
    return first_visit(
        today,
        national_site_visit,
        lambda day: heritage_visit(day, "موزه ملی ایران", r"موزه(?:ٔ| ی)? ملی ایران", "the National Museum of Iran"),
    )


def niavaran_visit(today):
    return first_visit(
        today,
        lambda day: niavaran_site_visit(day, NIAVARAN + "cat/158"),
        lambda day: niavaran_site_visit(day, NIAVARAN),
        lambda day: heritage_visit(
            day, "مجموعه فرهنگی تاریخی نیاوران",
            r"(?:کاخ موزه های (?:مجموعه )?|مجموعه (?:فرهنگی[ \-ـ]+تاریخی |کاخ ))نیاوران",
            "the Niavaran palace complex",
        ),
    )
