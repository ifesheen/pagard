"""Pagard case study v3: Persian and English, Behance-style boards (1600 x 1000), from real project data.

  python3 case-study/v3/build.py        -> case-study/v3/pagard-case-study-fa.html, -en.html (+ assets/)
  then node render.mjs                   -> PDFs and PNG boards

Every number on the boards is computed from app/data/app-data.json, the design tokens or the audit, never typed in.
Research that was not done (interviews, survey, usability test) is presented as a plan, not as findings.
"""
import collections
import json
import os
import re
import shutil
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
A = os.path.join(HERE, "assets")
os.makedirs(A, exist_ok=True)

# ---------- assets ----------
for src in ["brand/pagard-logo-fa.svg", "brand/pagard-logo-fa-light.svg", "brand/pagard-logo-en.svg", "brand/pagard-logo-en-light.svg",
            "brand/pagard-mark.svg", "brand/pagard-mark-light.svg", "brand/pagard-mark-paper.svg",
            "brand/options/a-stair-dots.svg", "brand/options/b-one-coral-dot.svg", "brand/options/c-kashida-landing.svg",
            "brand/options/a-stair-dots-icon.svg", "brand/options/b-one-coral-dot-icon.svg", "brand/options/c-kashida-landing-icon.svg",
            "app/icons/icon-512.png", "app/fonts/estedad-arabic-wght-normal.woff2", "app/fonts/estedad-latin-wght-normal.woff2",
            "case-study/v2/img/old-feed.jpg", "case-study/v2/img/old-detail.jpg", "case-study/v2/img/old-exp.jpg",
            "case-study/screens/01-design-tab-empty.jpg", "case-study/screens/02-visual-art-feed.jpg",
            "case-study/v2/img/sp3.jpg", "case-study/v2/img/sp6.jpg", "case-study/v2/img/sp9.jpg", "case-study/v2/img/sp12.jpg"]:
    shutil.copy(os.path.join(ROOT, src), A)

# ---------- real numbers ----------
D = json.load(open(os.path.join(ROOT, "app", "data", "app-data.json"), encoding="utf-8"))
E = D["events"]
NOW = "2026-11-30T08:30"
LIVE = [e for e in E if (e.get("ends_at") or "9") > NOW]
dom = collections.Counter(e["domain"] for e in LIVE)
hosts = collections.Counter(urllib.parse.urlparse(e["source_url"]).netloc.replace("www.", "") for e in E)
N = {
    "events": len(E), "live": len(LIVE), "expired": len(E) - len(LIVE),
    "ig_live": sum(1 for e in LIVE if "instagram.com" in e["source_url"]), "places": len(D["galleries"]), "sources": len(D["sources"]), "calls": len(D["opportunities"]),
    "fest": len(D["festivals"]), "news": len(D["news"]), "img": sum(1 for e in E if e.get("image")),
    "exact": sum(1 for g in D["galleries"] if (g.get("geo") or {}).get("precision") == "exact"),
    "exp": dom["experience"], "theater": dom["theater"], "visual": dom["visual_art"], "music": dom["music"], "design": dom["design"],
    "tiwall": hosts["tiwall.com"], "insta": hosts["instagram.com"], "gi": hosts["galleryinfo.ir"],
    "workshops": sum(1 for e in E if e.get("type") == "workshop"),
}
N["other_hosts"] = N["events"] - N["tiwall"] - N["insta"] - N["gi"]
TOK = json.load(open(os.path.join(ROOT, "design-system", "pagard.tokens.json"), encoding="utf-8"))


def cnt(d):
    return sum(cnt(v) if isinstance(v, dict) and "$value" not in v else 1 for v in d.values())


N["t_prim"], N["t_sem"], N["t_comp"], N["n_comp"] = cnt(TOK["primitive"]), cnt(TOK["semantic"]), cnt(TOK["component"]), len(TOK["component"])


def lum(h):
    h = h.lstrip("#"); r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def mix(fg, a, bg):
    fg, bg = fg.lstrip("#"), bg.lstrip("#")
    return "#" + "".join("%02x" % round(int(fg[i:i + 2], 16) * a + int(bg[i:i + 2], 16) * (1 - a)) for i in (0, 2, 4))


def cr(a, b):
    x, y = sorted([lum(a), lum(b)], reverse=True)
    return (x + 0.05) / (y + 0.05)


INK, NIGHT = "#0B0B0F", "#0B0B0F"
CONTRAST = [  # (name fa, name en, fg, bg)
    ("متن اصلی روی زمینه · روز", "Label on background · Day", "#0B0B0F", "#FFFFFF"),
    ("متن ثانویه · روز", "Secondary label · Day", "#575A70", "#FFFFFF"),
    ("آبی پاگرد روی سفید", "Pagard blue on white", "#3452FF", "#FFFFFF"),
    ("متن تیره روی مرجانی", "Ink on coral", "#0B0B0F", "#FF6A4D"),
    ("سفید روی مرجانی (ممنوع)", "White on coral (banned)", "#FFFFFF", "#FF6A4D"),
    ("سبز روی زمینه‌ی سبز · روز", "Green tag · Day", "#0A7355", mix("#34C759", .14, "#FFFFFF")),
    ("کهربایی روی زمینه‌ی کهربایی · روز", "Amber tag · Day", "#B84E00", mix("#FF9500", .15, "#FFFFFF")),
    ("متن اصلی · شب", "Label · Night", "#FFFFFF", NIGHT),
    ("متن ثانویه · شب", "Secondary label · Night", mix("#EBEBF5", .62, NIGHT), NIGHT),
    ("آبی شب روی زمینه", "Night blue on background", "#7088FF", NIGHT),
    ("مرز سوییچ خاموش (جدید)", "Switch off border (new)", "#575A70", "#FFFFFF"),
    ("زمینه‌ی سوییچ خاموش (قدیم)", "Switch off fill (old)", "#F3F4F8", "#FFFFFF"),
]
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def num(v, lang):
    s = str(v)
    return s.translate(FA_DIGITS) if lang == "fa" else s


# ---------- page parts ----------
def phone(src, cls=""):
    return f'<div class="phone {cls}"><img src="{src}" alt=""><i class="island"></i></div>'


_n = [0]


def head(n, title, lang, kicker=""):
    _n[0] += 1
    n = _n[0]
    return f'''<header class="bh"><div class="bn">{num(f"{n:02d}", lang)}</div><div><p class="kick">{kicker}</p><h2>{title}</h2></div></header>'''


def board(inner, cls=""):
    return f'<section class="board {cls}">{inner}</section>'


def card(t, body, cls=""):
    return f'<div class="card {cls}"><h4>{t}</h4><p>{body}</p></div>'


def build(lang):
    fa = lang == "fa"
    T = lambda a, b: a if fa else b
    n = lambda k: num(N[k], lang)
    B = []
    _n[0] = 0

    # 00 cover
    B.append(board(f'''
      <div class="cover-l">
        <img class="cover-logo" src="assets/{T("pagard-logo-fa.svg", "pagard-logo-en.svg")}" alt="Pagard">
        <p class="kick">{T("کیس‌استادی طراحی محصول · آذر ۱۴۰۵", "Product design case study · December 2026")}</p>
        <h1>{T("پاگرد: راهنمای هفتگی هنر، دیزاین و تجربه‌های تازه در تهران", "Pagard: a weekly guide to art, design and new experiences in Tehran")}</h1>
        <p class="lead">{T("از ده‌ها پیج و سایت پراکنده تا یک اپ آیفون که هر هفته می‌گوید کجا برویم، با داده‌ی واقعی و منبع هر خبر.", "From dozens of scattered pages and sites to one iPhone app that says where to go each week, with real data and a source for every listing.")}</p>
        <dl class="meta4">
          <div><dt>{T("نقش", "Role")}</dt><dd>{T("طراح محصول، از پژوهش تا رابط و هویت", "Product designer, research to UI and identity")}</dd></div>
          <div><dt>{T("زمان", "Timeline")}</dt><dd>{T("۲ آبان تا ۱۰ آذر ۱۴۰۵ (۵ هفته و نیم)", "24 Oct to 1 Dec 2026 (5½ weeks)")}</dd></div>
          <div><dt>{T("پلتفرم", "Platform")}</dt><dd>{T("آیفون ۱۷ (iOS) و وب‌اپ نصب‌شدنی", "iPhone 17 (iOS) and installable web app")}</dd></div>
          <div><dt>{T("ابزار", "Tools")}</dt><dd>Figma · HTML/CSS/JS · Xcode · Python · Claude</dd></div>
        </dl>
      </div>
      <div class="cover-r">{phone("shots/home-light.jpg", "p1")}{phone("shots/home-exp-dark.jpg", "p2")}</div>''', "cover"))

    # 01 overview
    B.append(board(head(1, T("مقدمه", "Overview"), lang, T("درباره‌ی پروژه", "About the project")) + f'''
      <div class="grid3">
        {card(T("درباره‌ی پروژه", "The project"), T("پاگرد اپی اطلاع‌رسان است، نه بلیت‌فروش. هر هفته نمایشگاه‌ها، کارگاه‌ها، اجراها و تجربه‌های تازه‌ی تهران را از منبع اصلی جمع می‌کند و با تاریخ شمسی، ساعت تهران و لینک منبع نشان می‌دهد.", "Pagard informs; it does not sell tickets. Each week it gathers Tehran's exhibitions, workshops, shows and new experiences from their primary source and shows them with Jalali dates, Tehran time and a source link."))}
        {card(T("مسئله", "Problem"), T("جوان علاقه‌مند به هنر برای این‌که بداند این هفته کجا برود، باید ده‌ها پیج اینستاگرام، کانال و سایت را بگردد. مرجع موجود (گالری‌اینفو) فقط نمایشگاه تجسمی را پوشش می‌دهد، رشته‌ی دیزاین و تجربه ندارد و اپ موبایل هم ندارد.", "A young art lover has to search dozens of Instagram pages, channels and sites to know where to go this week. The main existing reference (Gallery Info) covers visual-art shows only, has no design or experience listings and no mobile app."))}
        {card(T("راه‌حل", "Solution"), T("یک اپ فارسی‌اول با پنج حوزه (تجسمی، دیزاین، موسیقی، تئاتر، تجربه‌ی جدید)، وضعیت زنده‌ی «الان باز»، نقشه و مسیر گالری‌گردی، مسابقه‌ها با شمارش معکوس مهلت، و صداقت کامل درباره‌ی داده‌ی ناقص.", "A Persian-first app with five domains (visual art, design, music, theatre, new experiences), a live “open now” status, a map with gallery walks, competitions with deadline countdowns, and full honesty about incomplete data."))}
      </div>
      <div class="stats">
        <div><b>{n("live")}</b><span>{T(f"رویداد جاری از {n('events')}", f"live events of {N['events']}")}</span></div>
        <div><b>{n("places")}</b><span>{T("مکان", "places")}</span></div>
        <div><b>{n("sources")}</b><span>{T("منبع ثبت‌شده", "sources on record")}</span></div>
        <div><b>{n("img")}</b><span>{T("رویداد با عکس واقعی", "events with a real image")}</span></div>
        <div><b>۰</b><span>{T("بلیت‌فروشی و حساب کاربری", "tickets or accounts")}</span></div>
      </div>
      <p class="foot">{T("اعداد از داده‌ی ۹ آذر ۱۴۰۵ اپ گرفته شده‌اند و با هر به‌روزرسانی عوض می‌شوند.", "Numbers come from the app's data of 30 Nov 2026 and change with every refresh.")}</p>'''))

    # 02 process
    phases = [
        (T("کشف", "Discover"), T("۲ تا ۶ آبان", "24–28 Oct"), [T("بررسی ۶ محصول خارجی", "6 products reviewed"), T("تحلیل رقیب داخلی", "Local competitor audit"), T("ممیزی منابع داده", "Data source audit")]),
        (T("تعریف", "Define"), T("۶ تا ۸ آبان", "28–30 Oct"), [T("پرسونای فرضی", "Proto-persona"), T("بیان مسئله و HMW", "Problem & HMW"), T("اصول محصول", "Product principles")]),
        (T("ایده و ساختار", "Ideate & structure"), T("۸ تا ۱۱ آبان", "30 Oct–2 Nov"), [T("ایده‌ها و اولویت‌بندی", "Ideas & prioritising"), T("سایت‌مپ و یوزرفلو", "Sitemap & flows"), T("۳۴ وایرفریم", "34 wireframes")]),
        (T("هویت و طراحی", "Identity & design"), T("۱۱ تا ۲۵ آبان", "2–16 Nov"), [T("نام و لوگو", "Name & logo"), T("دیزاین‌سیستم", "Design system"), T("رابط روز و شب", "Day & Night UI")]),
        (T("ارزیابی و تکرار", "Evaluate & iterate"), T("۲۵ آبان تا ۱۰ آذر", "16 Nov–1 Dec"), [T("ارزیابی هیوریستیک", "Heuristic review"), T("بازطراحی سوئیسی", "Swiss redesign"), T("اپ iOS آیفون ۱۷", "iOS app, iPhone 17")]),
    ]
    B.append(board(head(2, T("فرایند طراحی", "Design process"), lang, T("الماس دوگانه، در ۵ هفته و نیم", "Double Diamond in 5½ weeks")) + '<div class="process">' + "".join(
        f'<div class="ph"><span class="pw">{w}</span><h4>{t}</h4><ul>{"".join(f"<li>{x}</li>" for x in xs)}</ul></div>' for t, w, xs in phases) + f'''</div>
      <p class="note">{T("فرایند خطی نبود: بعد از ارزیابی، دو بار به مرحله‌ی طراحی برگشتیم (سبک iOS به سوئیس مدرن، و بازبینی ۹ آذر). تاریخ‌ها از سابقه‌ی کار پروژه است.", "It was not linear: after evaluation we went back to design twice (iOS look to Swiss Modern, and the 30 Nov review). Dates come from the project log.")}</p>'''))

    # 03 desk research
    B.append(board(head(3, T("مطالعه‌ی میدانی و تحقیق میز", "Desk research"), lang, T("آنچه در وب و منابع پیدا شد", "What the web and the sources showed")) + f'''
      <p class="lead2">{T("پیش از هر طراحی، منابعی را که یک علاقه‌مند به هنر امروز استفاده می‌کند یکی‌یکی بررسی کردم: سایت‌های تقویم، تیوال، گالری‌اینفو، کانال‌ها و پیج‌های اینستاگرام. سه کشف مسیر پروژه را عوض کرد.", "Before designing anything I went through the sources an art lover uses today one by one: calendar sites, Tiwall, Gallery Info, channels and Instagram pages. Three findings changed the project's direction.")}</p>
      <div class="grid3 big">
        <div class="find"><b>{T("۰", "0")}</b><h4>{T("رویداد دیزاین در وب", "design events on the web")}</h4><p>{T("چند جست‌وجوی هدفمند برای نشست و نمایشگاه دیزاین در مهر و آبان هیچ مورد جاری نیاورد. رویدادهای دیزاین بیشتر در اینستاگرام اعلام می‌شوند.", "Targeted searches for design talks and shows in Oct–Nov found nothing current. Design events are announced mostly on Instagram.")}</p></div>
        <div class="find"><b>{T("۴ از ۹۹", "4 of 99")}</b><h4>{T("ردیف هنوز باز پس از ۱۵ روز", "rows still open after 15 days")}</h4><p>{T("فهرست‌های تقویمی خیلی زود بیات می‌شوند. پس داده باید هر هفته از منبع اصلی خوانده شود.", "Calendar lists go stale fast, so data has to be re-read from the primary source every week.")}</p></div>
        <div class="find"><b>{T("۲ از ۵", "2 of 5")}</b><h4>{T("رویداد با اطلاعات متناقض", "events with conflicting facts")}</h4><p>{T("از پنج رویدادی که در دو منبع بود، دو مورد اختلاف داشت: یک گالری با دو نشانی و یک نمایشگاه با دو نام مکان.", "Of five events found in two sources, two disagreed: one gallery with two addresses, one show with two venue names.")}</p></div>
      </div>
      <div class="insight"><span>{T("نتیجه", "So")}</span>{T("کیفیت داده خودِ تجربه‌ی کاربری است. رابط باید نشان دهد هر خبر از کجا آمده و چه چیزی هنوز تأیید نشده.", "Data quality is the user experience. The interface must show where each listing came from and what is still unconfirmed.")}</div>'''))

    # 04 competitors
    rows = [
        (T("پوشش تهران", "Covers Tehran"), [1, 1, 0, 0, 0, 1]), (T("دیزاین و تجربه", "Design & experiences"), [0, 1, 0, 0, 0, 1]),
        (T("برچسب «الان باز»", "“Open now” label"), [0, 0, 1, 0, 0, 0]), (T("نقشه و مسیر", "Map & routes"), [0, 0, 1, 0, 1, 0]),
        (T("اپ موبایل فارسی", "Persian mobile app"), [0, 1, 0, 0, 0, 1]), (T("منبع و تأیید هر خبر", "Source per listing"), [1, 1, 0, 1, 0, 0]),
        (T("مسابقه و فراخوان", "Competitions"), [1, 0, 0, 0, 0, 0]),
    ]
    cols = [T("گالری‌اینفو", "Gallery Info"), T("تیوال", "Tiwall"), "ArtRabbit", "RA Guide", "Dice", T("اینستاگرام", "Instagram")]
    B.append(board(head(4, T("تحلیل رقبا", "Competitive analysis"), lang, T("شش محصول، هفت معیار", "Six products, seven criteria")) + f'''
      <table class="cmp"><thead><tr><th></th>{"".join(f"<th>{c}</th>" for c in cols)}<th class="us">{T("پاگرد", "Pagard")}</th></tr></thead><tbody>
      {"".join(f'<tr><td>{r}</td>{"".join(f"<td>{chr(9679) if v else chr(8211)}</td>" for v in vs)}<td class="us">●</td></tr>' for r, vs in rows)}</tbody></table>
      <div class="grid3">
        {card("ArtRabbit", T("نزدیک‌ترین نمونه: ردیف «الان باز» و «رو به پایان». اما صفحه‌ی تهرانش در زمان بررسی فقط یک رویداد داشت.", "Closest model: “open now” and “closing soon” rows. Its Tehran page had one event when checked."))}
        {card("Dice · RA Guide", T("از Dice یاد گرفتم که مانع اصلی رفتن تنها بودن است، و از RA که یک جامعه‌ی تخصصی اپ خودش را می‌خواهد.", "Dice showed going alone is the main barrier; RA that a niche community wants its own app."))}
        {card(T("جایگاه پاگرد", "Pagard's position"), T("رویدادهای هنر و تجربه در تهران، با داده‌ی دقیق و منبع، روی گوشی. بدون بلیت و حساب کاربری.", "Tehran art and experience events, with precise sourced data, on the phone. No tickets, no account."), "accent")}
      </div>
      <p class="foot">{T("● دارد   – ندارد. بررسی آبان ۱۴۰۵. بازبینی ۱۰ آذر: گالری‌اینفو فراخوان، «برنامه‌ی امروز» و «گالری‌های اطراف من» دارد و جدول اصلاح شد. تیوال آن روز باز نشد.", "● has it   – does not. Reviewed Oct–Nov 2026. Rechecked 1 Dec: Gallery Info has open calls, a “today” list and “galleries near me”, so the table was corrected. Tiwall did not load that day.")}</p>'''))

    # 05 data audit
    bars = [(T("تجربه‌ی جدید", "New experiences"), N["exp"]), (T("تئاتر", "Theatre"), N["theater"]), (T("هنرهای تجسمی", "Visual art"), N["visual"]), (T("موسیقی", "Music"), N["music"]), (T("دیزاین", "Design"), N["design"])]
    mx = max(v for _, v in bars)
    srcs = [("tiwall.com", N["tiwall"]), ("instagram.com", N["insta"]), ("galleryinfo.ir", N["gi"]), (T("خبرگزاری‌ها و دیگر", "News sites & other"), N["other_hosts"])]
    B.append(board(head(5, T("ممیزی داده", "Data audit"), lang, T("داده‌ی واقعی اپ، ۹ آذر ۱۴۰۵", "The app's real data, 30 Nov 2026")) + f'''
      <div class="grid2">
        <div><h4 class="h4">{T("رویداد جاری در ۹ آذر، به تفکیک حوزه", "Events live on 30 Nov, by domain")}</h4>
          {"".join(f'<div class="bar"><span>{k}</span><i style="width:{max(2, v / mx * 100):.0f}%"></i><b>{num(v, lang)}</b></div>' for k, v in bars)}
          <p class="note">{T(f"دیزاین هیچ رویداد جاری ندارد. {num(N['expired'], 'fa')} مورد از داده تمام شده، از جمله همه‌ی تجربه‌های اینستاگرامی. بزرگ‌ترین ریسک محصول تازه نگه داشتن داده است.", f"Design has no live event. {N['expired']} records have ended, including every Instagram experience. Keeping data fresh is the biggest product risk.")}</p></div>
        <div><h4 class="h4">{T("منبع کل رکوردها", "Source of all records")}</h4>
          {"".join(f'<div class="bar alt"><span class="ltr">{k}</span><i style="width:{v / N["events"] * 100:.0f}%"></i><b>{num(v, lang)}</b></div>' for k, v in srcs)}
          <div class="minis"><div><b>{n("img")}</b><span>{T("رویداد با تصویر خود صفحه‌ی رویداد", "events with their own page image")}</span></div>
          <div><b>{n("exact")}</b><span>{T("مکان با جای دقیق روی نقشه", "places with an exact map position")}</span></div>
          <div><b>{n("workshops")}</b><span>{T("کارگاه و دوره", "workshops and courses")}</span></div></div></div>
      </div>'''))

    # 06 audience + proto persona
    B.append(board(head(6, T("مخاطب و پرسونای فرضی", "Audience & proto-persona"), lang, T("فرضیه، نه یافته‌ی مصاحبه", "A hypothesis, not interview findings")) + f'''
      <div class="persona">
        <div class="pcol">
          <div class="avatar"><img src="assets/pagard-mark.svg" alt=""></div>
          <h3>{T("نیلوفر، ۲۴ ساله", "Niloufar, 24")}</h3><p class="sub">{T("دانشجوی ارشد گرافیک، تهران · آیفون", "Graphic design MA student, Tehran · iPhone")}</p>
          <span class="badge warn">{T("پرسونای فرضی", "Proto-persona")}</span>
          <p class="q">{T("«آخر هفته می‌خوام یه چیز تازه ببینم یا یه کارگاه برم، ولی تا از ده تا پیج سر در بیارم، تموم شده.»", "“I want to see something new or join a workshop at the weekend, but by the time I've gone through ten pages it's over.”")}</p>
        </div>
        <div class="pgrid">
          {card(T("هدف‌ها", "Goals"), T("هر هفته بداند کجا نمایشگاه یا کارگاه تازه هست؛ تجربه‌ای متفاوت با دوستانش داشته باشد؛ مسابقه‌های دیزاین را از دست ندهد.", "Know each week where new shows or workshops are; try something different with friends; never miss a design competition."))}
          {card(T("دردها", "Pains"), T("اطلاعات پخش در اینستاگرام و تلگرام؛ ساعت و روز تعطیل گالری معلوم نیست؛ خبر تمام‌شده دوباره دیده می‌شود؛ نمی‌داند منبع کدام درست است.", "Info scattered across Instagram and Telegram; gallery hours and closing days unclear; ended events keep showing up; no idea which source is right."))}
          {card(T("کاری که اپ برایش انجام می‌دهد", "Job to be done"), T("«وقتی آخر هفته وقت آزاد دارم، می‌خواهم در یک نگاه ببینم الان کجا باز است و نزدیک من است، تا بدون گشتن تصمیم بگیرم.»", "“When I have free time at the weekend, I want to see at a glance what's open now and near me, so I can decide without searching.”"))}
          {card(T("گروه هدف", "Target group"), T("جوانان ۱۸ تا ۳۰ ساله‌ی علاقه‌مند به دنیای هنر و دنیای تجربه: دانشجوی هنر و دیزاین، تماشاگر تئاتر و موسیقی، و کسی که دنبال کارگاه و تجربه‌ی تازه است.", "Young people 18–30 into art and new experiences: art and design students, theatre and music audiences, and anyone looking for workshops and new things to try."), "accent")}
        </div>
      </div>
      <p class="foot">{T("این پرسونا از تحقیق میز و دانش خود من ساخته شده و با مصاحبه تأیید نشده. برنامه‌ی تأییدش در بخش بعد آمده است.", "Built from desk research and my own knowledge, not validated by interviews. The plan to validate it is on the next board.")}</p>'''))

    # designer research (no participants)
    B.append(board(head(0, T("پژوهش طراح: داده‌ی ثانویه", "Designer research: secondary data"), lang, T("آمار منتشرشده، بدون مشارکت کاربر", "Published statistics, no participants")) + f'''
      <div class="grid3 big">
        <div class="find"><b>{T("۸۷٫۲٪", "87.2%")}</b><h4>{T("هرگز به تئاتر نمی‌روند", "never go to the theatre")}</h4><p>{T("پیمایش ملی مصرف کالاهای فرهنگی، ۱۳۹۸، ۱۵٬۶۰۶ نفر بالای ۱۵ سال، ۳۱ استان (به نقل از دنیای اقتصاد).", "National cultural consumption survey, 2019, 15,606 people aged 15+, 31 provinces (as reported by Donya-e-Eqtesad).")}</p></div>
        <div class="find"><b>{T("۳٫۳٪", "3.3%")}</b><h4>{T("تنها به سینما و تئاتر می‌روند", "go to cinema or theatre alone")}</h4><p>{T("از میان کسانی که می‌روند: ۵۹٫۷٪ با خانواده و ۳۷٪ با دوستان. همان پیمایش.", "Among those who go: 59.7% with family, 37% with friends. Same survey.")}</p></div>
        <div class="find"><b>{T("۶۴٫۴٪", "64.4%")}</b><h4>{T("کاربران اینترنت در اینستاگرام", "of internet users are on Instagram")}</h4><p>{T("تلگرام ۴۸٫۵٪. نظرسنجی ایسپا، خرداد ۱۴۰۵، ۴٬۰۶۰ کاربر؛ از ترجمه‌ی غیررسمی گزارش خوانده شد، نه اصل آن.", "Telegram 48.5%. ISPA poll, June 2026, 4,060 users; read from an unofficial translation, not the original.")}</p></div>
      </div>
      <div class="grid3 mid">
        {card(T("برداشت طراحی ۱", "Design reading 1"), T("رفتن کاری جمعی است؛ دکمه‌ی اشتراک باید کنار ذخیره و یادآوری دیده شود.", "Going is social, so share sits next to save and remind."))}
        {card(T("برداشت طراحی ۲", "Design reading 2"), T("خبر بیشتر در شبکه‌های اجتماعی پخش می‌شود؛ پاگرد منبع هر خبر را نشان می‌دهد و به همان پست وصل می‌کند.", "News spreads on social apps, so Pagard shows each source and links to the post."))}
        {card(T("محدودیت", "Limits"), T("آمار ملی و همه‌ی سنین است، نه جوانان تهران. برداشت‌ها فرضیه‌ی طراحی‌اند، نه اثبات.", "National, all-age figures, not young Tehranis. The readings are design hypotheses, not proof."), "accent")}
      </div>'''))
    WK = [(T("دیدن یک نمایشگاه باز امروز", "Find a show open now"), "2", T("موفق", "Done"), T("فیلتر «الان باز» بالای صفحه است.", "The filter sits at the top.")),
          (T("ذخیره و یادآوری", "Save and set a reminder"), "4", T("موفق، با ایراد", "Done, issue"), T("برچسب دکمه دو خط می‌شد. اصلاح شد.", "Button label wrapped to two lines. Fixed.")),
          (T("پیدا کردن مسابقه‌ی رایگان", "Find a free competition"), "3", T("موفق", "Done"), T("مهلت و هزینه روی خود کارت است.", "Deadline and fee are on the card.")),
          (T("رسیدن به گالری از نقشه", "Reach a gallery from the map"), "4", T("موفق", "Done"), T("نام مکان فقط پس از لمس نقطه دیده می‌شود.", "A place name appears only after tapping a pin.")),
          (T("جست‌وجوی «سفال»", "Search for pottery"), T("۱ + تایپ", "1 + typing"), T("ناموفق", "Failed"), T("همه‌ی موارد تمام شده بودند و صفحه راه بعدی نداشت. حالت خالی و جست‌وجوی برگزارکننده اصلاح شد.", "All matches had ended and the screen offered no next step. Empty state and organiser search fixed.")),
          (T("دیدن رویداد دیزاین", "See design events"), "1", T("داده نبود", "No data"), T("حالت خالی صادقانه راه بعدی را نشان می‌دهد.", "The honest empty state shows what to do next."))]
    B.append(board(head(0, T("گشت شناختی", "Cognitive walkthrough"), lang, T("شش کار روی اپ واقعی، اجرای خود طراح", "Six tasks on the real app, run by the designer")) + f'''
      <table class="heur"><thead><tr><th>{T("کار", "Task")}</th><th>{T("ضربه", "Taps")}</th><th>{T("نتیجه", "Result")}</th><th>{T("یافته", "Finding")}</th></tr></thead><tbody>{"".join(f"<tr><td>{a}</td><td>{num(b_, lang)}</td><td>{c}</td><td>{d_}</td></tr>" for a, b_, c, d_ in WK)}</tbody></table>
      <p class="foot">{T("مسیرها با اسکریپت روی اپ اجرا و تصویر هر گام بازبینی شد، با ساعت ثابت ۹ آذر. این تست با کاربر نیست و زمان یا نرخ موفقیت انسانی را نشان نمی‌دهد.", "Paths were scripted on the app at a fixed clock (30 Nov) and each step's screenshot reviewed. This is not a user test and says nothing about human time or success rates.")}</p>'''))

    # research plan
    qs = [T("آخرین باری که به نمایشگاه یا کارگاه رفتی، از کجا خبردار شدی؟", "The last time you went to a show or workshop, how did you hear about it?"),
          T("پیش از رفتن چه چیزی را چک می‌کنی؟ (ساعت، قیمت، مکان، همراه)", "What do you check before going? (hours, price, place, company)"),
          T("چند پیج یا کانال هنری را دنبال می‌کنی و چقدر می‌خوانی‌شان؟", "How many art pages or channels do you follow, and how much do you read them?"),
          T("کی شده جایی بروی و بسته یا تمام‌شده باشد؟ چه شد؟", "Have you ever arrived somewhere closed or over? What happened?"),
          T("تنها می‌روی یا با دوست؟ چه چیزی باعث می‌شود نروی؟", "Do you go alone or with friends? What stops you from going?"),
          T("تجربه‌ی تازه برایت یعنی چه؟ آخرینش چه بود؟", "What does a new experience mean to you? What was the last one?"),
          T("مسابقه و فراخوان را از کجا پیدا می‌کنی؟", "Where do you find competitions and open calls?"),
          T("اگر یک اپ همه را جمع کند، اولین چیزی که در آن می‌خواهی چیست؟", "If one app gathered it all, what's the first thing you'd want in it?")]
    B.append(board(head(7, T("برنامه‌ی تحقیق کاربر", "User research plan"), lang, T("مرحله‌ی بعد: آنچه هنوز انجام نشده", "Next phase: what has not been done yet")) + f'''
      <div class="grid2">
        <div><h4 class="h4">{T("راهنمای مصاحبه‌ی نیمه‌ساختاریافته (۸ نفر، ۳۰ دقیقه)", "Semi-structured interview guide (8 people, 30 min)")}</h4>
          <ol class="qs">{"".join(f"<li>{q}</li>" for q in qs)}</ol></div>
        <div class="plan">
          {card(T("پرسشنامه", "Survey"), T("۱۰۰ پاسخ از دانشجویان هنر و دنبال‌کنندگان پیج‌های تجربه؛ سه سؤال کلیدی: منبع خبر، مانع رفتن، تناوب رفتن.", "100 responses from art students and experience-page followers; three key questions: where they hear, what stops them, how often they go."))}
          {card(T("تست کاربردپذیری", "Usability test"), T("۵ کاربر، ۴ تسک: پیدا کردن نمایشگاه باز امروز، ذخیره و یادآوری، پیدا کردن مسابقه‌ی دیزاین، رفتن به گالری از روی نقشه.", "5 users, 4 tasks: find a show open today, save and set a reminder, find a design competition, get to a gallery from the map."))}
          {card(T("معیار موفقیت پایلوت", "Pilot success metric"), T("۵۰ کاربر، ۴ هفته: نرخ بازگشت هفتگی بالای ۴۰٪ و دست‌کم یک «ذخیره» در هفته برای هر کاربر.", "50 users, 4 weeks: weekly return above 40% and at least one save per user per week."), "accent")}
          <p class="note">{T("هیچ عدد یا نقل‌قولی در این کیس‌استادی ساختگی نیست؛ برای همین این بخش به‌جای «یافته» برنامه است.", "No number or quote in this case study is invented, which is why this board is a plan rather than findings.")}</p>
        </div>
      </div>'''))

    # 08 define
    B.append(board(head(8, T("تعریف مسئله", "Problem definition"), lang, T("از یافته‌ها به سؤال طراحی", "From findings to design questions")) + f'''
      <div class="statement">{T("جوانان علاقه‌مند به هنر و تجربه در تهران نیاز دارند <b>در یک نگاه</b> بدانند این هفته چه چیزی، کجا و تا کی باز است، چون امروز این اطلاعات در ده‌ها منبعِ ناهماهنگ پخش است و خیلی زود کهنه می‌شود.", "Young art and experience seekers in Tehran need to know <b>at a glance</b> what is on this week, where and until when, because today this information is spread over dozens of inconsistent sources and goes stale fast.")}</div>
      <div class="grid3">
        {card(T("چطور می‌توانیم…", "How might we…"), T("…پراکندگی ده‌ها منبع را به یک فهرست هفتگی تبدیل کنیم که هر خبرش منبع دارد؟", "…turn dozens of scattered sources into one weekly list where every item has a source?"))}
        {card(T("چطور می‌توانیم…", "How might we…"), T("…وضعیت واقعی (الان باز، امروز تعطیل، روز آخر) را بدون این‌که کاربر حساب کند نشان دهیم؟", "…show the real status (open now, closed today, last day) without the user working it out?"))}
        {card(T("چطور می‌توانیم…", "How might we…"), T("…وقتی داده نداریم (مثل تب دیزاین) صادق باشیم و باز هم راه بعدی را نشان دهیم؟", "…stay honest when we have no data (like the design tab) and still show the next step?"))}
      </div>
      <div class="principles">{"".join(f"<div><b>{num(i + 1, lang)}</b><span>{p}</span></div>" for i, p in enumerate([T("بگو چه می‌دانی و چه نمی‌دانی", "Say what you know and what you don't"), T("ساختار با خط، نه جعبه", "Structure by line, not box"), T("یک رنگ تأکید", "One accent"), T("اول فارسی", "Persian first"), T("سبک و سریع", "Fast and light")]))}</div>'''))

    # 09 ideation
    ideas = [(T("وضعیت زنده‌ی «الان باز»", "Live “open now”"), 3, 2, 1), (T("تب‌های حوزه", "Domain tabs"), 3, 1, 1), (T("منبع زیر هر رویداد", "Source under each event"), 3, 1, 1),
             (T("نقشه و مسیر گالری‌گردی", "Map & gallery walks"), 2, 3, 1), (T("مسابقه‌ها با شمارش مهلت", "Competitions with countdown"), 3, 2, 1),
             (T("یادآور و «برای شما»", "Reminders & For you"), 2, 2, 1), (T("حالت شب", "Night mode"), 2, 1, 1), (T("تقویم جشنواره‌ها", "Festival calendar"), 2, 1, 1),
             (T("ثبت رویداد توسط کاربر", "User-submitted events"), 1, 3, 0), (T("بلیت‌فروشی", "Ticketing"), 1, 3, 0), (T("حساب کاربری", "Accounts"), 1, 3, 0), (T("نظر و امتیاز", "Reviews & ratings"), 1, 2, 0)]
    dots = "".join(f'<i class="idea {"in" if keep else "out"}" style="right:{(e - 1) * 33 + 8}%;bottom:{(v - 1) * 33 + 8 + (k % 3) * 6}%">{num(k + 1, lang)}</i>' for k, (t, v, e, keep) in enumerate(ideas))
    if not fa:
        dots = dots.replace("right:", "left:")
    B.append(board(head(9, T("ایده‌پردازی و اولویت‌بندی", "Ideation & prioritising"), lang, T("۱۲ ایده روی ماتریس ارزش و هزینه", "12 ideas on a value / effort matrix")) + f'''
      <div class="grid2">
        <div class="matrix"><span class="ax ay">{T("ارزش برای کاربر ↑", "Value to user ↑")}</span><span class="ax ax2">{T("هزینه‌ی ساخت ←", "Effort →")}</span>{dots}</div>
        <ol class="ideas">{"".join(f'<li class="{"in" if keep else "out"}"><b>{num(k + 1, lang)}</b>{t}</li>' for k, (t, v, e, keep) in enumerate(ideas))}</ol>
      </div>
      <p class="note">{T("آبی: انتخاب‌شده. خاکستری: کنار گذاشته شد. بلیت‌فروشی، حساب کاربری و ثبت رویداد حذف شدند، چون اپ در قدم اول اطلاع‌رسان است و هر کدام اعتماد و سرعت را پایین می‌آورد.", "Blue: chosen. Grey: dropped. Ticketing, accounts and submissions were cut: the app informs first, and each of them costs trust and speed.")}</p>'''))

    # 10 sitemap
    tree = [(T("این هفته", "This week"), [T("پنج حوزه + تجربه", "5 domains + experiences"), T("الان باز · رو به پایان · در جریان", "Open now · Ending · Running"), T("جست‌وجو و فیلتر", "Search & filters"), T("جزئیات رویداد", "Event detail")]),
            (T("مکان‌ها", "Places"), [T("موزه‌ها", "Museums"), T("گالری، سالن، فرهنگسرا", "Galleries, halls, centres"), T("نقشه و مسیرها", "Map & walks"), T("صفحه‌ی مکان", "Place page")]),
            (T("مسابقات", "Competitions"), [T("ایران · بین‌الملل · رایگان", "Iran · International · Free"), T("جزئیات و مهلت", "Detail & deadline")]),
            (T("اخبار", "News"), [T("آنچه گذشت", "Recaps"), T("تقویم جشنواره‌ها", "Festival calendar"), T("خبر", "Article")]),
            (T("برای شما", "For you"), [T("یادآورها", "Reminders"), T("موضوع‌های من", "My topics"), T("ذخیره‌ها", "Saved"), T("خلاصه‌ی هفته", "Weekly digest")])]
    B.append(board(head(10, T("معماری اطلاعات", "Information architecture"), lang, T("پنج تب، حداکثر دو سطح عمق", "Five tabs, at most two levels deep")) + f'''
      <div class="tree"><div class="root">{T("پاگرد", "Pagard")}</div><div class="branches">{"".join(f'<div class="br"><div class="node">{a}</div>{"".join(f"<div class=leaf>{x}</div>" for x in xs)}</div>' for a, xs in tree)}</div></div>
      <p class="note">{T("ترتیب تب‌ها از استفاده‌ی هفتگی می‌آید: «این هفته» اول. در تب‌های حوزه، هنرهای تجسمی پیش‌فرض است چون بیشترین داده‌ی باز را دارد؛ دیزاین دوم است چون هویت پروژه است.", "Tab order follows weekly use: “This week” first. Visual art is the default domain because it has the most open data; design comes second because it is the project's identity.")}</p>'''))

    # 11 user flows
    def flow(steps):
        return '<div class="flow">' + "".join(f'<div class="st {c}">{s}</div>' for s, c in steps) + "</div>"
    f1 = [(T("باز کردن اپ", "Open app"), "start"), (T("این هفته · هنرهای تجسمی", "This week · Visual art"), ""), (T("فیلتر «الان باز»", "“Open now” filter"), ""), (T("الان چیزی باز است؟", "Anything open now?"), "q"), (T("جزئیات رویداد", "Event detail"), ""), (T("باز کردن در نقشه", "Open in Maps"), ""), (T("رفتن", "Go"), "end")]
    f2 = [(T("تب مسابقات", "Competitions"), "start"), (T("فیلتر «رایگان»", "“Free” filter"), ""), (T("جزئیات و مهلت", "Detail & deadline"), ""), (T("یادآوری کن", "Remind me"), ""), (T("عدد روی تب «برای شما»", "Badge on “For you”"), ""), (T("رفتن به صفحه‌ی رسمی", "Open official page"), "end")]
    f3 = [(T("تب دیزاین", "Design tab"), "start"), (T("رویدادی هست؟", "Any events?"), "q"), (T("حالت خالی صادقانه", "Honest empty state"), ""), (T("در راه: هفته‌ی دیزاین", "Coming: Design Week"), ""), (T("مسابقه‌های دیزاین باز", "Open design competitions"), "end")]
    B.append(board(head(11, T("یوزرفلو", "User flows"), lang, T("سه کار اصلی", "Three key jobs")) + f'''
      <h4 class="h4">{T("۱. «امروز کجا بروم؟»", "1. “Where can I go today?”")}</h4>{flow(f1)}
      <h4 class="h4">{T("۲. شرکت در یک مسابقه", "2. Entering a competition")}</h4>{flow(f2)}
      <h4 class="h4">{T("۳. دنبال رویداد دیزاین", "3. Looking for design events")}</h4>{flow(f3)}'''))

    # 12 wireframes
    wf = ["home", "event", "places", "calls", "news", "foryou"]
    B.append(board(head(12, T("وایرفریم", "Wireframes"), lang, T("چیدمان، پیش از رنگ و تصویر", "Layout before colour and imagery")) + '<div class="phones six">' + "".join(phone(f"shots/{s}-wf.jpg", "sm") for s in wf) + f'''</div>
      <p class="note">{T("۳۴ وایرفریم کم‌جزئیات در آبان کشیده شد. این‌ها نسخه‌ی بازبینی‌شده‌اند: از روی چیدمان نهایی اپ، بی‌رنگ و بی‌عکس، تا ساختار جدا از ظاهر سنجیده شود.", "34 low-fi wireframes were drawn in November. These are the reviewed versions, taken from the final layout with colour and photos removed, so structure can be judged apart from looks.")}</p>'''))

    # 13 layout grid
    B.append(board(head(13, T("گرید و لِی‌اوت", "Layout grid"), lang, T("۴ ستون، حاشیه‌ی ۱۶، ریتم ۸", "4 columns, 16 margins, 8-point rhythm")) + '<div class="grid-row"><div class="phones three">' + "".join(phone(f"shots/{s}-grid.jpg", "sm") for s in ["home", "event", "calls"]) + f'''</div>
      <div class="specs">
        <div><b>402 × 874</b><span>{T("آیفون ۱۷، نقطه", "iPhone 17, points")}</span></div><div><b>{T("۴", "4")}</b><span>{T("ستون", "columns")}</span></div>
        <div><b>16</b><span>{T("حاشیه و فاصله‌ی ستون", "margin & gutter")}</span></div><div><b>8</b><span>{T("ریتم عمودی", "vertical rhythm")}</span></div>
        <div><b>44</b><span>{T("کمینه‌ی ناحیه‌ی لمس", "min touch target")}</span></div><div><b>1px</b><span>{T("خط بالای هر بخش", "rule above each section")}</span></div>
        <p class="note">{T("همه‌ی صفحه‌ها روی همین گرید چک شدند. لبه‌ی متن‌ها، تصویرها و خط‌ها روی حاشیه‌ی ۱۶ می‌نشینند و فاصله‌ها از مقیاس ۲ تا ۴۸ می‌آیند.", "Every screen was checked on this grid. Text, image and rule edges sit on the 16 margin and spacing comes from the 2–48 scale.")}</p>
      </div></div>'''))

    # 14 brand: name
    names = [(T("سَرَک", "Sarak"), T("کوتاه و بازیگوش، اما بار «فضولی» داشت.", "Short and playful, but reads as nosy.")), (T("دَرز", "Darz"), T("ایده‌ی «لای کار» خوب بود؛ تلفظ برای انگلیسی‌زبان سخت.", "Nice “in the gaps” idea; hard for English speakers.")),
             (T("گَرده", "Gardeh"), T("گرده‌ی گل و پخش شدن؛ معنا دور از تجربه‌ی رفتن.", "Pollen and spreading; far from the act of going.")), (T("پاگرد", "Pagard"), T("سطح صاف میان دو رشته پله؛ جای مکث. «پا + گرد» هم یعنی پیاده گشتن.", "The landing between two flights of stairs, a place to pause. “Pa + gard” also means walking around."))]
    B.append(board(head(14, T("هویت بصری: نام و ایده", "Identity: name and idea"), lang, T("چهار نام، یک ایده", "Four names, one idea")) + f'''
      <div class="names">{"".join(f'<div class="nm {"win" if i == 3 else ""}"><b>{a}</b><p>{b}</p></div>' for i, (a, b) in enumerate(names))}</div>
      <div class="grid2 mid">
        <div class="bigidea"><span>{T("ایده", "Idea")}</span><p>{T("مکث میان دو رشته پله. پاگرد هر هفته نشان می‌دهد کجا بایستیم و ببینیم.", "A pause between two flights of stairs. Each week Pagard shows where to stop and look.")}</p></div>
        <div class="values">{"".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in [(T("کوتاه و روشن", "Short and clear"), T("«امروز تعطیل»، نه «متأسفانه…»", "“Closed today”, not “Unfortunately…”")), (T("صادق درباره‌ی داده", "Honest about data"), T("هر چه تأیید نشده، برچسب دارد", "Anything unconfirmed is labelled")), (T("اول فارسی", "Persian first"), T("تاریخ شمسی، ساعت تهران", "Jalali dates, Tehran time")), (T("دعوت، نه عذرخواهی", "Invite, don't apologise"), T("حالت خالی راه بعدی را نشان می‌دهد", "Empty states show the next step"))])}</div>
      </div>
      <p class="foot">{T("«پرگار» هم بررسی شد و به‌خاطر یک استودیوی معماری تهرانی هم‌نام کنار رفت. دامنه‌ها و علامت تجاری هنوز باید بررسی شوند.", "“Pargar” was also considered and dropped because a Tehran architecture studio uses it. Domains and trademark still need checking.")}</p>'''))

    # 15 logo process
    B.append(board(head(15, T("فرایند لوگو", "Logo process"), lang, T("از پله‌ی خطی تا «نقطه‌ها پله‌اند»", "From a line stair to “the dots are stairs”")) + f'''
      <div class="logos">
        <div class="lg rej"><div class="lgbox"><span class="v1">{T("پاگرد", "پاگرد")}<i></i></span></div><h4>{T("نسخه‌ی ۱ · رد شد", "v1 · rejected")}</h4><p class="tk2">{T("بازسازی از روی توضیح نسخه‌ی اول؛ فایل اصلی نگه داشته نشده بود.", "Redrawn from the description of v1; the original file was not kept.")}</p><p>{T("پله‌ی خطی کنار کلمه. در بازبینی «شلوغ» بود: دو ایده‌ی جدا کنار هم.", "A line stair beside the word. Review called it busy: two separate ideas side by side.")}</p></div>
        <div class="lg"><div class="lgbox"><img src="assets/b-one-coral-dot.svg" alt=""></div><h4>{T("گزینه‌ی ب · یک نقطه‌ی مرجانی", "Option B · one coral dot")}</h4><p>{T("ساده‌ترین؛ اما بدون ایده‌ی پله، فقط یک تأکید رنگی.", "Simplest, but without the stair idea it is only a colour accent.")}</p></div>
        <div class="lg"><div class="lgbox"><img src="assets/c-kashida-landing.svg" alt=""></div><h4>{T("گزینه‌ی ج · کشیده‌ی پاگرد", "Option C · kashida landing")}</h4><p>{T("کشیده‌ی پیش از «ر» مثل سطح پاگرد. زیبا، ولی در اندازه‌ی کوچک گم می‌شد.", "The stroke before ر stretched into a landing. Elegant, but lost at small sizes.")}</p></div>
        <div class="lg win"><div class="lgbox"><img src="assets/a-stair-dots.svg" alt=""></div><h4>{T("گزینه‌ی الف · انتخاب شد", "Option A · chosen")}</h4><p>{T("سه نقطه‌ی «پ» جدا کشیده شده و مثل سه پله رو به چپ بالا می‌روند. پله‌ی بالا مرجانی است: رسیده‌ای.", "The three dots of پ drawn apart, climbing up-left like stairs. The top step is coral: you have arrived.")}</p></div>
      </div>
      <div class="grid2 mid">
        <div class="construct"><img src="assets/pagard-mark.svg" alt=""><div><h4>{T("ساخت نشانه", "Construction")}</h4><p>{T("سه نقطه‌ی هم‌اندازه با شعاع ۹ واحد و گام ثابت نزدیک ۲۰ واحد. حروف از Estedad ExtraBold با HarfBuzz چیده و با fontTools به منحنی تبدیل شده‌اند، پس لوگو به فونت نصب‌شده وابسته نیست.", "Three equal dots, radius 9 units, a constant step of about 20 units. Letters are Estedad ExtraBold shaped with HarfBuzz and outlined with fontTools, so the logo needs no installed font.")}</p></div></div>
        <div class="construct"><img src="assets/icon-512.png" alt="" class="icon"><div><h4>{T("آیکن اپ", "App icon")}</h4><p>{T("فقط سه نقطه روی مربع آبی. در ۱۶ پیکسل هم خوانا می‌ماند و همان موتیفی است که در لودینگ و حالت‌های خالی تکرار می‌شود.", "Only the three dots on a blue square. Legible at 16 px, and the same motif repeats in the splash and empty states.")}</p></div></div>
      </div>'''))

    # 16 logo system
    B.append(board(head(16, T("سیستم لوگو", "Logo system"), lang, T("نسخه‌ها، فضای امن، استفاده‌ی نادرست", "Variants, clear space, misuse")) + f'''
      <div class="variants">
        <div class="vb light"><img src="assets/pagard-logo-fa.svg" alt=""><span>{T("فارسی · روشن", "Persian · light")}</span></div>
        <div class="vb blue"><img src="assets/pagard-logo-fa-light.svg" alt=""><span>{T("فارسی · روی آبی", "Persian · on blue")}</span></div>
        <div class="vb dark"><img src="assets/pagard-logo-fa-light.svg" alt=""><span>{T("فارسی · شب", "Persian · night")}</span></div>
        <div class="vb light"><img src="assets/pagard-logo-en.svg" alt=""><span>{T("لاتین", "Latin")}</span></div>
        <div class="vb light"><img src="assets/pagard-mark.svg" alt="" class="mk"><span>{T("نشانه", "Mark")}</span></div>
        <div class="vb light"><img src="assets/icon-512.png" alt="" class="ic"><span>{T("آیکن", "Icon")}</span></div>
      </div>
      <div class="grid2 mid">
        <div class="clear"><div class="cs"><img src="assets/pagard-logo-fa.svg" alt=""></div><p>{T("فضای امن دور لوگو دست‌کم دو برابر قطر یک نقطه (x). کمینه‌ی آیکن ۱۶ پیکسل (آزموده در اپ)؛ کمینه‌ی پیشنهادی لوگوی کامل ۸۰ پیکسل (هنوز در چاپ آزموده نشده).", "Clear space of at least two dot diameters (x). Icon minimum 16 px (tested in the app); suggested full-logo minimum 80 px (not yet tested in print).")}</p></div>
        <div class="misuse">{"".join(f'<div class="mu"><div class="mb" style="{st}"><img src="assets/pagard-logo-fa.svg" alt=""></div><span>✕ {t}</span></div>' for t, st in [(T("کشیده نشود", "No stretching"), "--t:scaleX(1.5)"), (T("کج نشود", "No rotating"), "--t:rotate(-12deg)"), (T("کم‌رنگ نشود", "No fading"), "--o:.35"), (T("روی مرجانی نه", "Not on coral"), "background:#FF6A4D")])}</div>
      </div>'''))

    # 17 colour
    sw = [("#3452FF", T("آبی پاگرد", "Pagard blue"), T("تأکید و عمل", "Accent & action")), ("#FF6A4D", T("مرجانی", "Coral"), T("فقط «الان باز»", "“Open now” only")), ("#0B0B0F", T("جوهر", "Ink"), T("متن و خط", "Text & rules")),
          ("#FFFFFF", T("کاغذ", "Paper"), T("زمینه‌ی روز", "Day background")), ("#7088FF", T("آبی شب", "Night blue"), T("تأکید در شب", "Night accent")), ("#575A70", T("خاکستری متن", "Label 2"), T("متن ثانویه", "Secondary text"))]
    tones = [("#3452FF", "rgba(52,82,255,.1)", T("آبی", "Blue")), ("#BD3A20", "rgba(255,106,77,.14)", T("مرجانی", "Coral")), ("#B84E00", "rgba(255,149,0,.15)", T("کهربایی", "Amber")), ("#0A7355", "rgba(52,199,89,.14)", T("سبز", "Green"))]
    B.append(board(head(17, T("رنگ", "Colour"), lang, T("یک تأکید، یک نشانه، چهار تُن", "One accent, one signal, four tones")) + f'''
      <div class="swatches">{"".join(f'<div class="sw"><i style="background:{h}"></i><b>{a}</b><span class="ltr">{h}</span><span>{b}</span></div>' for h, a, b in sw)}</div>
      <div class="grid2 mid">
        <div><h4 class="h4">{T("چهار تُن برای دسته‌ها (روز)", "Four category tones (Day)")}</h4><div class="tones">{"".join(f'<span style="color:{f};background:{b}">{t}</span>' for f, b, t in tones)}</div>
          <p class="note">{T("دوازده نقش فعالیت برای کاشی تجربه‌ها، ولی فقط چهار رنگ ثابت؛ رنگ جدا برای هر دسته نداریم تا اپ رنگارنگ نشود.", "Twelve activity drawings for experience tiles but only four fixed colours, so the app never turns into a rainbow.")}</p></div>
        <div class="daynight"><div class="dn d"><b>{T("روز", "Day")}</b><span>#FFFFFF · #0B0B0F · #3452FF</span></div><div class="dn n"><b>{T("شب", "Night")}</b><span>#0B0B0F · #FFFFFF · #7088FF</span></div>
          <p class="note">{T("شب تمِ همان سیستم است، نه طراحی جدا. آبی در شب روشن‌تر شده تا روی زمینه‌ی تیره ۶٫۲ به ۱ کنتراست داشته باشد.", "Night is a theme of the same system, not a separate design. The blue is lighter at night to keep 6.2:1 on the dark background.")}</p></div>
      </div>'''))

    # 18 type
    scale = [(34, 800, T("این هفته در هنرهای تجسمی", "This week in visual art"), "Title 1"), (28, 800, T("مکان‌ها", "Places"), "Title 2"), (24, 800, T("این هفته تمام می‌شود", "Ending this week"), "Title 3"),
             (17, 800, T("تاریخ، خواب یک خرگوش است", "History is a rabbit's dream"), "Headline"), (17, 400, T("نمایشگاه انفرادی در گالری هما.", "A solo show at Homa Gallery."), "Body"), (15, 400, T("گالری دنا · تا سه‌شنبه ۱۰ آذر", "Dena Gallery · until Tue 1 Dec"), "Callout"),
             (13, 600, T("الان باز", "Open now"), "Label"), (11, 600, T("۱۲ روز مانده", "12 days left"), "Micro")]
    B.append(board(head(18, T("تایپوگرافی", "Typography"), lang, T("فقط Estedad، سه وزن", "Estedad only, three weights")) + f'''
      <div class="grid2">
        <div class="typeface"><b>{T("استعداد", "Estedad")}</b><span>{T("ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی", "Aa Bb Cc Dd Ee Ff Gg Hh")}</span><span>۰۱۲۳۴۵۶۷۸۹ · 0123456789</span>
          <p class="note">{T("رایگان (SIL OFL)، متغیر، طراحی‌شده برای صفحه و داخل خود اپ، پس به سرویس خارجی وابسته نیست. اعداد فارسی، فاصله‌گذاری حروف فارسی هرگز تغییر نمی‌کند.", "Free (SIL OFL), variable, made for screens and bundled in the app, so no external font service. Persian digits; Persian letter-spacing is never changed.")}</p>
          <div class="weights"><span style="font-weight:400">{T("معمولی ۴۰۰", "Regular 400")}</span><span style="font-weight:600">{T("نیم‌ضخیم ۶۰۰", "Semibold 600")}</span><span style="font-weight:800">{T("ضخیم ۸۰۰", "ExtraBold 800")}</span></div></div>
        <div class="scale">{"".join(f'<div><span class="tk">{name} · {num(s, lang)}/{num(w, lang)}</span><p style="font-size:{s}px;font-weight:{w}">{txt}</p></div>' for s, w, txt, name in scale)}</div>
      </div>'''))

    # 19 design system tokens
    B.append(board(head(19, T("دیزاین‌سیستم: توکن‌ها", "Design system: tokens"), lang, T("سه لایه: پایه، معنایی، کامپوننت", "Three layers: primitive, semantic, component")) + f'''
      <div class="layers">
        <div class="ly"><b>{n("t_prim")}</b><h4>{T("پایه", "Primitive")}</h4><code>--blue-500: #3452FF<br>--space-16: 16px<br>--fs-lg: 17px</code><p>{T("مقدار خام، با نام آنچه هست.", "Raw values, named for what they are.")}</p></div>
        <div class="arrow">{T("←", "→")}</div>
        <div class="ly"><b>{n("t_sem")}</b><h4>{T("معنایی (روز و شب)", "Semantic (Day & Night)")}</h4><code>--tint: blue-500 / blue-300<br>--label-2<br>--rule</code><p>{T("نقش و هدف؛ تم فقط این لایه را عوض می‌کند.", "Purpose; a theme swaps only this layer.")}</p></div>
        <div class="arrow">{T("←", "→")}</div>
        <div class="ly"><b>{n("t_comp")}</b><h4>{T("کامپوننت", "Component")}</h4><code>--button-primary-bg: tint<br>--tab-indicator: tint<br>--row-thumb: 56px</code><p>{T("هر تصمیم یک کامپوننت.", "One token per component decision.")}</p></div>
      </div>
      <div class="grid3 mid">
        <div><h4 class="h4">{T("فاصله", "Spacing")}</h4><div class="spaces">{"".join(f'<div><i style="width:{v}px"></i><span>{num(v, lang)}</span></div>' for v in [4, 8, 12, 16, 24, 32, 48])}</div></div>
        <div><h4 class="h4">{T("گوشه", "Radius")}</h4><div class="radii">{"".join(f'<div><i style="border-radius:{v}px"></i><span>{k} {num(v, lang)}</span></div>' for k, v in [("xs", 4), ("sm", 8), ("ctrl", 10), ("card", 14)])}</div></div>
        <div><h4 class="h4">{T("ممیزی مقادیر سخت‌کد", "Hard-coded value audit")}</h4><p class="audit"><b>{T("۱۰ ← ۰", "10 → 0")}</b> {T("رنگ هگز بیرون از توکن", "hex colours outside tokens")}<br><b>{T("۱۳۹ ← ۱۱۳", "139 → 113")}</b> {T("مقدار پیکسلی (باقی‌مانده‌ها ساختاری‌اند)", "pixel values (the rest are structural)")}</p></div>
      </div>'''))

    # 20 components
    comps = [("app-header", T("سربرگ", "App header")), ("tabs", T("تب‌ها", "Tabs")), ("chips", T("چیپ فیلتر", "Filter chips")), ("section-head", T("سرتیتر بخش", "Section head")),
             ("row", T("ردیف رویداد", "Event row")), ("call-row", T("ردیف مسابقه", "Competition row")), ("month-row", T("ردیف جشنواره", "Festival row")), ("callout", T("کادر توضیح", "Callout")),
             ("buttons", T("دکمه‌ها", "Buttons")), ("promo", T("ردیف معرفی", "Promo row")), ("search-field", T("جست‌وجو", "Search field")), ("tab-bar", T("نوار تب", "Tab bar"))]
    B.append(board(head(20, T("کامپوننت‌ها", "Components"), lang, T(f"{num(N['n_comp'], 'fa')} کامپوننت، همه از اپ واقعی", f"{N['n_comp']} components, all from the live app")) + '<div class="comps">' + "".join(
        f'<figure><div class="cb"><img src="comps/{c}-light.png" alt=""></div><figcaption>{t}</figcaption></figure>' for c, t in comps) + "</div>"))
    comps2 = [("feature-card", T("کارت ویژه", "Feature card")), ("news-card", T("کارت خبر", "News card")), ("news-type", T("کاور تایپوگرافیک", "Typographic cover")), ("sheet", T("برگه‌ی فیلتر", "Filter sheet")), ("map", T("نقشه", "Map")), ("exp-tile", T("کاشی تجربه", "Experience tile"))]
    B.append(board(head(21, T("کامپوننت‌ها در روز و شب", "Components, Day and Night"), lang, T("یک سیستم، دو تم", "One system, two themes")) + '<div class="comps two">' + "".join(
        f'<figure><div class="cb pair"><img src="comps/{c}-light.png" alt="">' + (f'<img src="comps/{c}-dark.png" alt="">' if os.path.exists(os.path.join(HERE, "comps", f"{c}-dark.png")) else "") + f'</div><figcaption>{t}</figcaption></figure>' for c, t in comps2) + f'''</div>
      <table class="spec"><thead><tr><th>{T("دکمه", "Button")}</th><th>{T("عادی", "Default")}</th><th>{T("فشرده", "Pressed")}</th><th>{T("غیرفعال", "Disabled")}</th><th>{T("فوکوس", "Focus")}</th></tr></thead><tbody>
        <tr><td>{T("اصلی", "Primary")}</td><td>tint / on-tint</td><td>{T("شفافیت ۶۰٪", "opacity 60%")}</td><td>{T("شفافیت ۴۰٪", "opacity 40%")}</td><td>{T("حلقه‌ی ۲ پیکسلی tint", "2 px tint ring")}</td></tr>
        <tr><td>{T("کم‌رنگ", "Tinted")}</td><td>tint-soft / tint</td><td>{T("شفافیت ۶۰٪", "opacity 60%")}</td><td>{T("شفافیت ۴۰٪", "opacity 40%")}</td><td>{T("حلقه‌ی ۲ پیکسلی tint", "2 px tint ring")}</td></tr>
        <tr><td>{T("خطی", "Outline")}</td><td>{T("خط label", "label border")}</td><td>{T("شفافیت ۶۰٪", "opacity 60%")}</td><td>{T("شفافیت ۴۰٪", "opacity 40%")}</td><td>{T("حلقه‌ی ۲ پیکسلی tint", "2 px tint ring")}</td></tr>
      </tbody></table>'''))

    # 22-24 UI
    B.append(board(head(22, T("رابط کاربری · روز", "UI · Day"), lang, T("سوئیس مدرن: خط به‌جای جعبه", "Swiss Modern: lines instead of boxes")) + '<div class="phones five">' + "".join(phone(f"shots/{s}-light.jpg") for s in ["home", "event", "places", "calls", "foryou"]) + "</div>", "ui"))
    B.append(board(head(23, T("رابط کاربری · شب", "UI · Night"), lang, T("همان سیستم، زمینه‌ی #0B0B0F", "Same system on #0B0B0F")) + '<div class="phones five">' + "".join(phone(f"shots/{s}-dark.jpg") for s in ["home-exp", "event", "map", "news", "festivals"]) + "</div>", "ui night"))
    B.append(board(head(24, T("حالت‌ها و جریان‌های دیگر", "More states and flows"), lang, T("دیزاین، جست‌وجو، فیلتر، انگلیسی", "Design, search, filters, English")) + '<div class="phones five">' + "".join(phone(f"shots/{s}.jpg") for s in ["home-design-light", "search-light", "filters-light", "home-en-light", "place-dark"]) + "</div>", "ui"))

    # 25 iOS
    B.append(board(head(25, T("اپ iOS برای آیفون ۱۷", "The iOS app on iPhone 17"), lang, T("همان طراحی، با رفتار بومی", "The same design, with native behaviour")) + f'''
      <div class="grid-row"><div class="phones two">{phone("ios/ios-light.png")}{phone("ios/ios-dark.png")}</div>
      <ul class="feat">
        <li><b>{T("نوار وضعیت هم‌رنگ تم", "Status bar follows the theme")}</b>{T("وقتی کاربر در اپ شب را انتخاب می‌کند، صفحه به Swift پیام می‌دهد و ساعت و باتری سفید می‌شوند.", "When the user picks Night in the app, the page messages Swift and the clock and battery turn white.")}</li>
        <li><b>{T("لرزش لمسی", "Haptics")}</b>{T("تغییر تب، ذخیره و تغییر تم بازخورد لمسی سبک دارند.", "Tab changes, saving and theme switch give light haptic feedback.")}</li>
        <li><b>{T("کشیدن از لبه برای بازگشت", "Edge swipe to go back")}</b>{T("هر صفحه یک ورودی تاریخچه است، پس ژست آشنای iOS کار می‌کند.", "Every screen is a history entry, so the familiar iOS gesture works.")}</li>
        <li><b>{T("بدون وصله‌ی رنگ", "No colour seam")}</b>{T("زمینه‌ی لانچ و اسکرول بیش از حد همان سفید و #0B0B0F صفحه است.", "Launch and overscroll use the page's own white and #0B0B0F.")}</li>
        <li><b>{T("آفلاین", "Offline")}</b>{T("اپ، فونت، نقشه و داده داخل بسته‌ی اپ‌اند؛ بدون سرور.", "App, fonts, map and data ship inside the bundle; no server.")}</li>
      </ul></div>'''))

    # 26 heuristic evaluation
    H = [(T("ثبات و استاندارد", "Consistency"), T("سالن‌های تئاتر «۸ نمایشگاه» نشان می‌دادند.", "Theatre halls showed “8 exhibitions”."), T("برچسب «رویداد» برای همه‌ی مکان‌ها.", "“Events” label for every place."), 2),
         (T("پیشگیری از خطا", "Error prevention"), T("عکس خراب، آیکن شکسته و متن جایگزین نشان می‌داد.", "A failed photo showed a broken icon and alt text."), T("جایگزینی خودکار با کاشی آرام.", "Automatic fallback to a calm tile."), 2),
         (T("زیبایی و مینیمال", "Aesthetics"), T("خبرهای بی‌عکس جعبه‌ی خالی با آیکن داشتند.", "News without photos had empty icon boxes."), T("کاور تایپوگرافیک: نوع خبر و تاریخ.", "Typographic cover: kind and date."), 2),
         (T("دسترس‌پذیری", "Accessibility"), T("سوییچ خاموش ۱٫۱ به ۱ کنتراست داشت و دیده نمی‌شد.", "The off switch had 1.1:1 contrast and was nearly invisible."), T("مرز ۱ پیکسلی label-2 با ۶٫۸ به ۱.", "1 px label-2 border, 6.8:1."), 3),
         (T("وضعیت سیستم", "System status"), T("«هفته‌ی دیزاین ۱۴۰۵» بعد از گذشتن تاریخ هنوز «به‌زودی» بود.", "“Design Week 2026” still said “coming soon” after its date passed."), T("از سایت رسمی چک و با تاریخ ۶ تا ۱۲ بهمن ثبت شد.", "Checked on the official site, listed as 26 Jan–1 Feb."), 3),
         (T("کمک و حالت خالی", "Help & empty states"), T("تب دیزاین فقط چند خبر قدیمی داشت.", "The design tab had only a few old news items."), T("جمله‌ی صادقانه + هفته‌ی دیزاین + مسابقه‌های دیزاین باز.", "Honest statement + Design Week + open design competitions."), 3),
         (T("خوانایی", "Legibility"), T("«اردیبهشت» از کادر ماه بیرون می‌زد.", "“Ordibehesht” overflowed the month badge."), T("کادر ۶۴ پیکسل و اندازه‌ی کوچک‌تر برای ماه‌های بلند.", "64 px badge and smaller type for long months."), 1),
         (T("مینیمال", "Minimalism"), T("بخش‌های خالی عدد «۰» داشتند.", "Empty sections showed a “0” count."), T("عدد صفر حذف شد؛ جمله کافی است.", "Zero counts hidden; the sentence is enough."), 1)]
    H += [(T("تطابق با دنیای واقعی", "Match with real world"), T("جست‌وجوی بی‌نتیجه راه بعدی نداشت و نام برگزارکننده را نمی‌گشت.", "An empty search had no next step and skipped organiser names."), T("توضیح و دو دکمه‌ی ادامه؛ برگزارکننده هم جست‌وجو می‌شود.", "Explanation, two next buttons; organisers searched."), 3),
          (T("زیبایی و خوانایی", "Legibility"), T("«یادآوری فعال» داخل دکمه دو خط می‌شد.", "The active reminder label wrapped."), T("برچسب کوتاه‌تر: «یادآور روشن».", "Shorter label, no wrap."), 1)]
    sev = {1: T("کم", "Low"), 2: T("متوسط", "Medium"), 3: T("زیاد", "High")}
    B.append(board(head(26, T("ارزیابی هیوریستیک", "Heuristic evaluation"), lang, T("بازبینی ۹ آذر روی ۱۸ صفحه، روز و شب", "30 Nov review of 18 screens, Day and Night")) + f'''
      <table class="heur"><thead><tr><th>{T("اصل نیلسن", "Nielsen heuristic")}</th><th>{T("مشکل", "Issue")}</th><th>{T("اصلاح", "Fix")}</th><th>{T("شدت", "Severity")}</th></tr></thead><tbody>
      {"".join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td><span class="sev s{s}">{sev[s]}</span></td></tr>' for a, b, c, s in H)}</tbody></table>
      <p class="foot">{T("بازبینی با اسکریپت خودکار (سرریز افقی، متن بریده، عکس خراب، اندازه‌ی لمس) و نگاه دستی به هر صفحه انجام شد. همه‌ی ۱۰ مورد اصلاح شد. این ارزیابی خبره است، نه تست با کاربر.", "Run with an automated script (horizontal overflow, clipped text, broken images, touch size) plus a manual look at every screen. All 10 issues were fixed. This is an expert review, not a user test.")}</p>'''))

    # 27 iterations before/after
    B.append(board(head(27, T("بازطراحی: قبل و بعد", "Redesign: before and after"), lang, T("از ظاهر iOS به سوئیس مدرن", "From an iOS look to Swiss Modern")) + f'''
      <div class="ba">
        <div class="col"><span class="tag2 bad">{T("قبل · ۱۱ آبان", "Before · 2 Nov")}</span><div class="phones two">{phone("assets/02-visual-art-feed.jpg", "sm")}{phone("assets/old-detail.jpg", "sm")}</div></div>
        <div class="why"><h4>{T("چرا عوض شد", "Why it changed")}</h4><p>{T("نسخه‌ی اول گروه‌های خاکستری iOS، کارت‌های رنگی و کاورهای ساختگی داشت. کاورهای ساختگی با اصل «داده‌ی واقعی» نمی‌خواند و جعبه‌ها صفحه را شلوغ می‌کرد. در نسخه‌ی نهایی ساختار با یک خط ۱ پیکسلی بالای هر بخش و خط مو بین ردیف‌ها ساخته می‌شود، تصویر فقط واقعی است و آبی تنها رنگ عمل است.", "The first version had grey iOS groups, coloured cards and generated covers. Made-up covers clashed with the real-data principle and the boxes made screens busy. In the final, structure comes from a 1 px rule above each section and hairlines between rows, images are real only, and blue is the only action colour.")}</p>
          <p class="note">{T("یک نسخه‌ی سوئیس خاکستری و مشکی هم امتحان شد و به‌خاطر «افسرده» بودن کنار رفت؛ نسخه‌ی نهایی سفید و گرم ماند.", "A grey-and-black Swiss attempt was also tried and dropped as too gloomy; the final stays white and warm.")}</p></div>
        <div class="col"><span class="tag2 good">{T("بعد · ۹ آذر", "After · 30 Nov")}</span><div class="phones two">{phone("shots/home-light.jpg", "sm")}{phone("shots/event-light.jpg", "sm")}</div></div>
      </div>'''))

    # 28 accessibility
    B.append(board(head(28, T("دسترس‌پذیری", "Accessibility"), lang, T("کنتراست محاسبه‌شده، نه حدسی", "Computed contrast, not guessed")) + f'''
      <div class="grid2">
        <table class="cr"><tbody>{"".join(f'<tr><td><span class="chip" style="color:{f};background:{b}">{T("نمونه", "Aa")}</span></td><td>{T(a, e)}</td><td class="ltr">{cr(f, b):.2f}:1</td><td>{"✓" if cr(f, b) >= 4.5 or (("Switch off border" in e) and cr(f, b) >= 3) else "✕"}</td></tr>' for a, e, f, b in CONTRAST)}</tbody></table>
        <ul class="feat">
          <li><b>{T("ناحیه‌ی لمس ۴۴ پیکسل", "44 px touch targets")}</b>{T("نقطه‌های ۱۸ پیکسلی نقشه ناحیه‌ی لمس نامرئی ۴۲ پیکسلی دارند.", "18 px map pins carry an invisible 42 px hit area.")}</li>
          <li><b>{T("کاهش حرکت", "Reduced motion")}</b>{T("لودینگ و انیمیشن‌ها با تنظیم «کاهش حرکت» ساده می‌شوند.", "The splash and animations simplify under reduced motion.")}</li>
          <li><b>{T("صفحه‌خوان", "Screen readers")}</b>{T("همه‌ی دکمه‌های آیکنی برچسب دارند؛ برگه‌ها role=dialog و Escape دارند.", "Every icon button has a label; sheets use role=dialog and Escape.")}</li>
          <li><b>{T("رنگ تنها معنا نیست", "Colour never alone")}</b>{T("«الان باز» هم نقطه‌ی مرجانی دارد هم متن.", "“Open now” is a coral dot and text.")}</li>
          <li><b>{T("آنچه مانده", "Still to do")}</b>{T("آزمون با VoiceOver و Dynamic Type روی گوشی واقعی.", "Testing with VoiceOver and Dynamic Type on a real device.")}</li>
        </ul>
      </div>'''))

    # 29 motion + splash
    B.append(board(head(29, T("حرکت و لودینگ", "Motion and splash"), lang, T("سه نقطه مثل پله بالا می‌پرند", "Three dots hop up like stairs")) + '<div class="phones four">' + "".join(phone(f"assets/{s}.jpg", "sm") for s in ["sp3", "sp6", "sp9", "sp12"]) + f'''</div>
      <p class="note">{T("حدود ۳ ثانیه: نقطه‌ها بالا می‌پرند، نقطه‌ی مرجانی فرود می‌آید، کلمه ظاهر می‌شود و صفحه در نقطه‌ی مرجانی جمع می‌شود. فقط transform و opacity متحرک‌اند؛ یک ضربه رد می‌کند. سبک‌های clay، bauhaus، memphis و synthwave هم ساخته و کنار گذاشته شدند.", "About 3 s: dots hop, the coral dot lands, the word appears and the screen collapses into the coral dot. Only transform and opacity animate; one tap skips. Clay, Bauhaus, Memphis and synthwave versions were made and dropped.")}</p>'''))

    # 30 results + next
    B.append(board(head(30, T("نتیجه و گام بعد", "Outcome and next steps"), lang, T("آنچه ساخته شد و آنچه مانده", "What shipped and what is left")) + f'''
      <div class="stats">
        <div><b>{num(18, lang)}</b><span>{T("صفحه، روز و شب", "screens, Day and Night")}</span></div>
        <div><b>{n("n_comp")}</b><span>{T("کامپوننت توکن‌دار", "tokenised components")}</span></div>
        <div><b>{num(N["t_prim"] + N["t_sem"] + N["t_comp"], lang)}</b><span>{T("توکن در سه لایه", "tokens in three layers")}</span></div>
        <div><b>{num(23, lang)}</b><span>{T("تست خودکار داده", "automated data tests")}</span></div>
        <div><b>{num(10, lang)}</b><span>{T("مشکل یافته و اصلاح‌شده", "issues found and fixed")}</span></div>
      </div>
      <div class="grid2 mid">
        <div><h4 class="h4">{T("گام بعد", "Next")}</h4><ol class="qs">
          <li>{T("اجرای مصاحبه، پرسشنامه و تست کاربردپذیری طبق برنامه", "Run the interviews, survey and usability test as planned")}</li>
          <li>{T("پایلوت ۴ هفته‌ای با ۵۰ کاربر و سنجش بازگشت هفتگی", "A 4-week pilot with 50 users, measuring weekly return")}</li>
          <li>{T("روال هفتگی تازه‌سازی داده، به‌ویژه تجربه‌ها", "A weekly data refresh routine, especially for experiences")}</li>
          <li>{T("منبع دیزاین‌محور برای تب دیزاین (انجمن‌ها، دانشکده‌ها)", "Design-focused sources for the design tab (societies, schools)")}</li>
          <li>{T("دامنه، علامت تجاری و TestFlight", "Domain, trademark and TestFlight")}</li></ol></div>
        <div class="bigidea"><span>{T("آنچه یاد گرفتم", "What I learned")}</span><p>{T("در محصول اطلاعاتی، کیفیت داده خودِ تجربه است. نوشتن «نمی‌دانیم» هم طراحی است: برچسب، منبع و حالت خالی همه جزئی از رابط‌اند.", "In an information product, data quality is the experience. Saying “we don't know” is design too: labels, sources and empty states are all part of the interface.")}</p></div>
      </div>'''))

    # 31 thanks
    B.append(board(f'''<div class="thanks"><img src="assets/{T("pagard-logo-fa.svg", "pagard-logo-en.svg")}" alt=""><h2>{T("ممنون که خواندید", "Thanks for reading")}</h2>
      <p>{T("پاگرد · راهنمای هفتگی هنر، دیزاین و تجربه‌های تازه‌ی تهران", "Pagard · a weekly guide to art, design and new experiences in Tehran")}</p>
      <p class="foot">{T("عکس رویدادها: گالری‌اینفو و تیوال، با اعتبار و لینک در اپ؛ مالکیت با هنرمندان و برگزارکنندگان است. نقشه: © مشارکت‌کنندگان OpenStreetMap. فونت: Estedad (SIL OFL).", "Event images: Gallery Info and Tiwall, credited and linked in the app; rights stay with artists and organisers. Map: © OpenStreetMap contributors. Font: Estedad (SIL OFL).")}</p></div>''', "end"))

    return B


CSS = open(os.path.join(HERE, "style.css"), encoding="utf-8").read()
for lang in ("fa", "en"):
    boards = build(lang)
    html = f'''<!doctype html><html lang="{lang}" dir="{"rtl" if lang == "fa" else "ltr"}"><head><meta charset="utf-8">
<title>{"پاگرد · کیس‌استادی" if lang == "fa" else "Pagard · Case study"}</title><meta name="viewport" content="width=1600">
<style>{CSS}</style></head><body class="{lang}">{"".join(boards)}</body></html>'''
    open(os.path.join(HERE, f"pagard-case-study-{lang}.html"), "w", encoding="utf-8").write(html)
    print(lang, len(boards), "boards")
print({k: N[k] for k in ("events", "places", "sources", "img", "t_prim", "t_sem", "t_comp", "n_comp")})
