"""Images that a publisher associates with a specific programme or place."""

import re
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlsplit


HOSTS = {
    "galleryinfo.ir": "گالری‌اینفو",
    "tiwall.com": "تیوال",
    "zbcdn.cloud": "تیوال",
    "gusanarthouse.com": "خانهٔ هنر گوسان",
    "tmoca.com": "موزهٔ هنرهای معاصر تهران",
    "espinashotels.com": "هتل اسپیناس پالاس",
    "deyhouse.com": "خانه دی",
    "livingintehran.com": "Living in Tehran",
    "davvvat.ir": "دعوت",
}
TELEGRAM_ORGANIZERS = {
    "tehrangrd": "تهران ایونت",
    "welcometoneverland13": "نورلند",
    "rossotrudnichestvo_in_iran": "خانهٔ روسی در تهران",
}
LABELS = {
    "event": ("تصویر منتشرشده برای رویداد", "Image published for this event"),
    "venue": ("عکس محل برگزاری", "Venue photograph"),
    "profile": ("تصویر معرفی مکان", "Venue profile image"),
    "collection": ("عکس آرشیوی مجموعهٔ برگزارکننده", "Archive photo of the organizer’s collection"),
    "context": ("عکس آرشیوی تزئینات تعطیلات در تهران", "Archive photo of holiday decorations in Tehran"),
}
IMAGE_PATH = re.compile(r"\.(?:jpe?g|png|webp|avif)$", re.I)


def image_host(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.username or parts.password:
        return ""
    return (parts.hostname or "").removeprefix("www.")


def remote_photo(src, page, kind):
    try:
        src = urldefrag(urljoin(page, src))[0] if src else ""
        origin = image_host(page)
        host = image_host(src)
        path = urlsplit(src).path
    except ValueError:
        return None
    if kind not in LABELS or not IMAGE_PATH.search(path):
        return None
    credit = HOSTS.get(origin)
    if origin == "t.me":
        post = re.fullmatch(r"/([a-z0-9_]+)/\d+/?", urlsplit(page).path, re.I)
        if kind != "event" or not post or not re.fullmatch(r"cdn\d+\.telesco\.pe", host) or not path.startswith("/file/"):
            return None
        credit = TELEGRAM_ORGANIZERS.get(post[1].lower())
    elif origin == "davvvat.ir":
        if (kind != "event" or host != "davvvat-dastyar-pjkyk.hs3.ir"
                or not re.fullmatch(r"/event/[0-9a-f]{10}/[^/]+/?", urlsplit(page).path)
                or not re.fullmatch(r"/dvvvt-img/tg-\d+-\d+\.webp", path)):
            return None
    elif origin == "commons.wikimedia.org":
        if (kind != "context" or host != "upload.wikimedia.org"
                or urlsplit(page).path != "/wiki/File:Christmas_Eve_Atmosphere_-_Tehran_5_Avash.webp"
                or path != "/wikipedia/commons/9/99/Christmas_Eve_Atmosphere_-_Tehran_5_Avash.webp"):
            return None
        credit = "محمد برنو / آوش، CC BY 4.0"
    elif host not in ({origin, "zbcdn.cloud"} if origin == "tiwall.com" else {origin}):
        return None
    if not credit:
        return None
    fa, en = LABELS[kind]
    return {"src": src, "page": page, "kind": kind, "credit": f"{credit} ({origin})",
            "label_fa": fa, "label_en": en}


class ImageTags(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.images = []
        self.preview = None
        self.text = []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img" and attrs.get("src"):
            self.images.append(attrs)
        if tag == "meta" and attrs.get("property") == "og:image" and not self.preview:
            self.preview = attrs.get("content")

    def handle_data(self, data):
        self.text.append(data)


def event_photo(page, url):
    host = image_host(url)
    path = urlsplit(url).path
    if host == "galleryinfo.ir":
        entry = re.fullmatch(r"/Event/fa/(\d+)/?", path, re.I)
        if entry:
            expected = f"/images/events/event_{entry[1]}.jpg"
            for img in ImageTags(page).images:
                src = img["src"]
                if img.get("id") == "mainimg" and urlsplit(src).path.lower() == expected:
                    return remote_photo(src, url, "event")
    elif host == "tiwall.com" and path.startswith("/p/"):
        return remote_photo(ImageTags(page).preview, url, "event")
    elif host == "gusanarthouse.com" and re.fullmatch(r"/exhibitions/[^/]+/?", path):
        slug = path.strip("/").split("/")[-1]
        prefix = f"/assets/img/exhibitions/{slug}/poster-"
        poster = next((im["src"] for im in ImageTags(page).images if im["src"].startswith(prefix)), None)
        return remote_photo(poster, url, "event")
    elif host == "tmoca.com" and path.startswith("/exhibitions/current/"):
        content = page.partition("elementor-widget-theme-post-content")[2]
        poster = next((im["src"] for im in ImageTags(content).images
                       if re.search(r"\bwp-image-\d+\b", im.get("class") or "")), None)
        return remote_photo(poster, url, "event")
    return None


def gallery_profile(page, url):
    entry = re.fullmatch(r"/Gallery/fa/(\d+)/?", urlsplit(url).path, re.I)
    if image_host(url) != "galleryinfo.ir" or not entry:
        return None
    expected = f"/images/galleries/gallery_{entry[1]}.jpg"
    for img in ImageTags(page).images:
        if img.get("id") == "imgGallery" and urlsplit(img["src"]).path.lower() == expected:
            return remote_photo(img["src"], url, "profile")
    return None


def tiwall_listing_photos(page):
    for slug, contents in re.findall(r"<a\b[^>]*class=['\"][^'\"]*\bitem-page\b[^'\"]*['\"][^>]*"
                                     r"href=['\"]/p/([a-zA-Z0-9._-]+)['\"][^>]*>(.*?)</a>", page, re.S):
        src = next((im["src"] for im in ImageTags(contents).images
                    if "page-image" in (im.get("class") or "").split()), None)
        url = f"https://www.tiwall.com/p/{slug}"
        photo = remote_photo(src, url, "event")
        if photo:
            yield url, photo


def tiwall_venue_photos(page):
    for venue, contents in re.findall(r'<a\b[^>]*href="/showcase\?filters=venue:(\d+)&(?:amp;)?w=where"[^>]*>(.*?)</a>',
                                      page, re.S):
        info = ImageTags(contents)
        name = " ".join(" ".join(info.text).split())
        url = f"https://www.tiwall.com/showcase?filters=venue:{venue}&w=where"
        photo = remote_photo(info.images[0]["src"], url, "profile") if info.images else None
        if name and photo:
            yield name, photo
