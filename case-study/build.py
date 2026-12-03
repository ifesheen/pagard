import base64, json, os, re, collections
from datetime import datetime, timedelta
ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "..", "app")
b64 = lambda p: base64.b64encode(open(p, "rb").read()).decode()
tpl = open(os.path.join(ROOT, "template.html"), encoding="utf-8").read()
d = json.load(open(os.path.join(APP, "data", "app-data.json"), encoding="utf-8"))

# word path (white) from the light logo
svg = open(os.path.join(APP, "icons", "pagard-logo-fa-light.svg"), encoding="utf-8").read()
word = re.search(r"<path[^>]*/>", svg).group(0)
word = re.sub(r'fill="[^"]*"', 'fill="#fff"', word)
word = '<g class="word">' + word + '</g>'

SOURCES = [
 {"id": "ig", "name": "اینستاگرام", "n": 156, "col": "#E1306C", "sample": ["سفالگری · نبات", "شمع‌سازی لیوانی · راوا", "پاستل روغنی · اکیپا"]},
 {"id": "tw", "name": "تیوال", "n": 145, "col": "#3452FF", "sample": ["پیانیست | دور چهارم", "هری پاتر", "کارگاه نگاه کارگردان"]},
 {"id": "gi", "name": "گالری اینفو", "n": 52, "col": "#8E6CFF", "sample": ["کاغذ تا منظره · گالری دوست", "پمپی: نسخه‌ی تهران · گالری هما", "تکاپو · گالری شکوه"]},
 {"id": "ic", "name": "ایران‌کنسرت", "n": 7, "col": "#FF6A4D", "sample": ["کنسرت‌های هفته، با تیوال چک‌شده"]},
 {"id": "nw", "name": "خبرگزاری‌ها", "n": 13, "col": "#34C759", "sample": ["فهرست‌های هفتگی، فقط برای تأیید دوم"]},
]
DEC = [
 ("داده","لایه‌ی داده برای همه‌ی هنرها، ولی دیزاین تب اول بود","فقط‌طراحی یعنی اپ خالی. همه‌چیز یعنی گم شدن تمایز. ترتیب تب‌ها از داده می‌آید. بعداً به خواست کاربر ترتیب عوض شد (هنرهای تجسمی اول، تجربه جدید بعد از تئاتر) و این فقط یک تنظیم بود."),
 ("داده","تب دیزاین هرگز با رویداد غیردیزاین پر نمی‌شود","اعتبار «دیزاین» از همین‌جا می‌آید. وقتی چیزی تأییدشده نیست، «هفته دیزاین تهران» با «به زودی» و لینک سایت رسمی می‌آید."),
 ("داده","صداقت درباره‌ی داده","هر رویداد منبعش را نشان می‌دهد. اگر منبع‌ها اختلاف دارند، اپ هشدار می‌دهد. جمله‌ای که پاگرد از روی منبع نوشته، همین را می‌گوید."),
 ("داده","فقط از صفحه‌ی خود منبع بخوان","فهرست‌های خبری مهم‌اند ولی بیات می‌شوند و گاهی نام لاتین گالری را با حدس فارسی می‌نویسند. ۵۲ نمایشگاه از صفحه‌ی خود گالری اینفو خوانده شد، با نام فارسی و مختصات دقیق."),
 ("داده","چیزی را که منبع نگفته نمی‌نویسیم","ساعت اجرای تیوال با اسکریپت بارگذاری می‌شود و خوانده نشد؛ اپ می‌نویسد «ساعت را در سایت بلیت‌فروشی ببینید». قیمت و مکان کارگاه‌های اکیپا هم در پست نبود."),
 ("داده","تقویم شمسی و ساعت تهران از پایه","تاریخ‌ها به UTC ذخیره و به شمسی نمایش داده می‌شوند. وضعیت «الان باز» از ساعت کار و روز تعطیل حساب می‌شود. جاوااسکریپت و پایتون روی ۴٬۳۸۳ روز مقایسه شدند."),
 ("محصول","وب‌اپ ایستا به‌جای اپ بومی","بدون فروشگاه اپل، روی هر هاست داخلی، سبک برای اینترنت کند. فونت‌ها هم داخل اپ‌اند."),
 ("محصول","حذف «ثبت رویداد»","اپ در قدم اول اطلاع‌رسان است. مخاطب می‌خواهد بداند کجا برود، نه فرم پر کند."),
 ("محصول","بخش «اخبار» با «آنچه گذشت»","برای کسی که نتوانسته برود، گزارش ماهانه‌ی کوتاه از نمایشگاه‌های تمام‌شده مهم‌تر از خبر خام است."),
 ("محصول","مسابقات به‌جای فراخوان","برای دیزاینر، فرصت شرکت کردن به اندازه‌ی رفتن به نمایشگاه مهم است. هر مسابقه مهلت، مبدأ و هزینه دارد."),
 ("محصول","«تجربه جدید» با کلیک روی پست اینستاگرام","کارگاه‌ها فقط در اینستاگرام‌اند. کارت برگزارکننده را می‌نویسد و پست خودش را باز می‌کند، پس کاربر ساعت و قیمت را از منبع می‌گیرد."),
 ("محصول","صفحه‌ی لودینگ با موشن هیجانی","سه نقطه‌ی «پ» پله بالا می‌روند، نقطه‌ی مرجانی فرود می‌آید، کلمه ظاهر می‌شود و صفحه در نقطه جمع می‌شود؛ یک ضربه آن را رد می‌کند و با «کاهش حرکت» ساده می‌شود."),
 ("ظاهر","هم‌خوان با iOS","کاربر هدف با آیفون کار می‌کند. الگوهای آشنا. نسخه‌ی مینیمال سوئیسی ساخته شد و کنار رفت، چون سرد و بی‌روح بود."),
 ("ظاهر","تب‌های متنی، نه آیکن","یک ردیف آیکن گرد هم امتحان شد، ولی نوشته‌ی تنها خواناتر بود. جست‌وجو و فیلتر دو آیکن بالای صفحه شدند."),
 ("ظاهر","عکس فقط واقعی و با اعتبار","اول فقط عکس‌های آزاد ویکی‌مدیا، بعد به خواست کاربر پوستر خود صفحه‌ی رویداد با اعتبار و لینک. هر جا عکس نبود، برش نقشه یا کاشی رنگی؛ هرگز تصویر ساختگی."),
 ("ظاهر","فونت استعداد","رایگان و آزاد، مدرن و ساخته‌شده برای صفحه. فایل‌ها داخل اپ‌اند چون اینترنت ایران ممکن است کند باشد."),
 ("برند","نام «پاگرد» و نشانه‌ی «نقطه‌ها پله‌اند»","چهار نام بررسی شد (سرک، درز، پاگرد، گرده). نسخه‌ی اول لوگو شلوغ بود؛ سه گزینه‌ی تازه ساخته شد و کاربر این را انتخاب کرد."),
]
WEEKNAMES = ["شنبه ۹", "یکشنبه ۱۰", "دوشنبه ۱۱", "سه‌شنبه ۱۲", "چهارشنبه ۱۳", "پنجشنبه ۱۴", "جمعه ۱۵"]
days = collections.OrderedDict((k, {"e": [], "n": [], "r": []}) for k in ["2026-10-31","2026-11-01","2026-11-02","2026-11-03","2026-11-04","2026-11-05","2026-11-06"])
for e in d["events"]:
    if e["domain"] != "experience" or not e.get("organizer"): continue
    day = (datetime.fromisoformat(e["starts_at"]) + timedelta(hours=3, minutes=30)).date().isoformat()
    if day not in days: continue
    key = "n" if "nabat" in e["organizer"] else "r" if "rava" in e["organizer"] else "e"
    days[day][key].append((e["title_fa"], e.get("start_time") or ((e.get("daily_hours") or {}).get("from")) or ""))
WEEK = []
for (k, v), nm in zip(days.items(), WEEKNAMES):
    sample = []
    for key, org in (("n", "نبات"), ("r", "راوا"), ("e", "اکیپا")):
        for t, tm in v[key][:3 if key != "e" else 3]:
            sample.append([t, org + (" · " + tm if tm else "")])
    WEEK.append({"name": nm, "e": len(v["e"]), "n": len(v["n"]), "r": len(v["r"]), "label": nm + " آبان: " + str(len(v["e"]) + len(v["n"]) + len(v["r"])).translate(str.maketrans("0123456789","۰۱۲۳۴۵۶۷۸۹")) + " کارگاه ثبت شده. چند نمونه:", "sample": sample[:6]})

ART = [(24,'<path d="M9 4h6M10 4c0 2-3 3-3 7 0 4 2 8 5 8s5-4 5-8c0-4-3-5-3-7"/>',"سفال"),(280,'<path d="M12 4a8 8 0 100 16c1.5 0 2-1 1.5-2s0-2 1.5-2h2a3 3 0 003-3c0-5-4-9-8-9z"/><circle cx="8" cy="11" r="1" fill="currentColor"/><circle cx="12" cy="8" r="1" fill="currentColor"/><circle cx="16" cy="10" r="1" fill="currentColor"/>',"نقاشی"),(38,'<path d="M12 3c1.6 2 2 3.2 0 5-2-1.8-1.6-3 0-5zM9 11h6v9H9z"/>',"شمع"),(320,'<path d="M8 10h8v10H8zM10 10V7h4v3M9 4h4"/>',"عطر"),(340,'<circle cx="12" cy="6.5" r="2.5"/><circle cx="7.5" cy="10.5" r="2.5"/><circle cx="16.5" cy="10.5" r="2.5"/><circle cx="12" cy="10.5" r="1.4"/><path d="M12 13v8"/>',"گل"),(14,'<path d="M6 12h12l-1.5 8h-9zM7 12c0-3 2-5 5-5s5 2 5 5M12 4v3"/>',"آشپزی"),(190,'<circle cx="7" cy="17" r="2.5"/><circle cx="17" cy="17" r="2.5"/><path d="M8.5 15L18 4M15.5 15L6 4"/>',"ساخت"),(150,'<rect x="5" y="5" width="14" height="14" rx="3"/><circle cx="9" cy="9" r="1" fill="currentColor"/><circle cx="15" cy="15" r="1" fill="currentColor"/><circle cx="12" cy="12" r="1" fill="currentColor"/>',"بازی"),(130,'<path d="M3 19l6-10 4 6 2-3 6 7z"/>',"طبیعت"),(262,'<path d="M5 5h14v6a7 7 0 01-14 0z"/><path d="M9 10h.01M15 10h.01M9 14a4 4 0 006 0"/>',"تئاتر"),(218,'<rect x="4" y="7" width="16" height="12" rx="2"/><path d="M4 11h16M8 7l2 4M13 7l2 4"/>',"فیلم"),(200,'<path d="M5 5h14v10H10l-4 4v-4H5z"/>',"گفتگو")]

shots = ["10-feed-visual-art", "11-experiences", "12-design-soon", "13-theatre", "14-detail-poster", "15-detail-sources", "19-feed-dark", "18-splash-3"]
phone = "".join('<img alt="" src="data:image/jpeg;base64,%s">' % b64(os.path.join(ROOT, "screens-v2", s + ".jpg")) for s in shots)

out = tpl
out = out.replace("__FONT_AR__", b64(os.path.join(APP, "fonts", "estedad-arabic-wght-normal.woff2")))
out = out.replace("__FONT_LA__", b64(os.path.join(APP, "fonts", "estedad-latin-wght-normal.woff2")))
out = out.replace("__WORD_PATH__", word)
out = out.replace("__PHONE_IMGS__", phone)
out = out.replace("__SOURCES__", json.dumps(SOURCES, ensure_ascii=False))
out = out.replace("__DECISIONS__", json.dumps([{"c": c, "t": t, "w": w} for c, t, w in DEC], ensure_ascii=False))
out = out.replace("__WEEK__", json.dumps(WEEK, ensure_ascii=False))
out = out.replace("__TILES__", json.dumps(ART, ensure_ascii=False))
out = out.replace("__DS_URL__", "https://claude.ai/artifact/JMAZxQCXVMjfS4BhmUpNEs")
open(os.path.join(ROOT, "pagard-case-study.html"), "w", encoding="utf-8").write(out)
print(len(out) // 1024, "KB")
