import sys
import unittest
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
from run import merge_automatic
from listing_photos import event_photo, tiwall_venue_photos
from weekly_refresh import EVENTS, combine, main, scheduled_week, validate_snapshot
from weekly_sources import HERITAGE_NEWS, NATIONAL_MUSEUM, NIAVARAN
from weekly_sources import calendar_window, national_visit, niavaran_visit, published_hours, tiwall_cards


class WeeklyRefreshTests(unittest.TestCase):
    def test_scheduled_week_keeps_a_delayed_friday_run_in_the_same_week(self):
        self.assertEqual(scheduled_week(date(2026, 12, 24)), "2026-12-24")
        self.assertEqual(scheduled_week(date(2026, 12, 25)), "2026-12-24")
        self.assertEqual(scheduled_week(date(2026, 12, 31)), "2026-12-31")

    def test_scheduled_refresh_skips_collection_and_deployment_after_success(self):
        with TemporaryDirectory() as working:
            output = Path(working) / "output"
            with patch("sys.argv", ["weekly_refresh.py", "--scheduled"]), \
                    patch.dict("os.environ", {"GITHUB_OUTPUT": str(output)}), \
                    patch("weekly_refresh.datetime") as clock, \
                    patch("weekly_refresh.load", return_value={"scheduled_week": "2026-12-24"}), \
                    patch("weekly_refresh.collect") as collect:
                clock.now.return_value = datetime.fromisoformat("2026-12-25T00:18:00+03:30")
                main()
            collect.assert_not_called()
            self.assertEqual(output.read_text(), "skip_deploy=true\n")

    def test_museum_refresh_preserves_the_last_scheduled_event_week(self):
        saved = {"events": [], "scheduled_week": "2026-12-24"}
        with patch("weekly_refresh.load", side_effect=lambda name, default: saved if name == EVENTS else default):
            stored = dict(combine([], [], {}, date(2026, 12, 28)))
        self.assertEqual(stored[EVENTS]["scheduled_week"], "2026-12-24")

    def test_gallery_info_uses_the_current_posters_image(self):
        body = ('<img id="mainimg" src="/Images/Events/Event_21732.jpg">'
                '<img src="/Images/Events/Event_21442.jpg">')
        url = "https://galleryinfo.ir/Event/fa/21732"
        self.assertEqual(event_photo(body, url)["src"], "https://galleryinfo.ir/Images/Events/Event_21732.jpg")
        self.assertIsNone(event_photo(body.replace("21732.jpg", "21442.jpg"), url))

    def test_tiwall_images_accept_only_source_media(self):
        url = "https://www.tiwall.com/p/example"
        page = '<meta property="og:image" content="https://zbcdn.cloud/files/cache/73091_poster.jpeg">'
        self.assertEqual(event_photo(page, url)["page"], url)
        self.assertIsNone(event_photo(page.replace("zbcdn.cloud", "unrelated.invalid"), url))
        venue = ('<a href="/showcase?filters=venue:9625&amp;w=where">'
                 '<img src="https://zbcdn.cloud/files/cache/69797_mehregan.jpeg">خانه نمایش مهرگان</a>')
        self.assertEqual(dict(tiwall_venue_photos(venue))["خانه نمایش مهرگان"]["kind"], "profile")

    def test_source_can_keep_previous_photo_when_the_new_page_has_none(self):
        url = "https://galleryinfo.ir/Event/fa/21732"
        old = {"source_url": url, "photo": {"src": "https://galleryinfo.ir/event.jpg"}}
        new = {"source_url": url, "title_fa": "عنوان تازه"}
        with patch("weekly_refresh.load", side_effect=lambda name, default:
                   {"events": [old]} if name == "extracted_weekly_automatic.json" else default):
            event = dict(combine([new], [], {}, date(2026, 12, 14)))["extracted_weekly_automatic.json"]["events"][0]
        self.assertEqual(event["title_fa"], "عنوان تازه")
        self.assertEqual(event["photo"], old["photo"])

    def test_partial_refresh_preserves_previous_source_records(self):
        old = {"source_url": "https://galleryinfo.ir/Event/fa/12", "date_start_iso": "2026-12-11"}
        new = {"source_url": "https://www.tiwall.com/p/play", "date_start_iso": "2026-12-18"}
        museum = {"visit_checked": "2026-12-10"}
        snapshots = {"extracted_weekly_automatic.json": {"events": [old]}, "museum_visits.json": {"tmoca": museum}}
        with patch("weekly_refresh.load", side_effect=lambda name, default: snapshots.get(name, default)):
            result = dict(combine([new], [], {}, date(2026, 12, 13)))
        self.assertEqual(result["extracted_weekly_automatic.json"]["events"], [old, new])
        self.assertEqual(result["museum_visits.json"]["tmoca"], museum)

    def test_published_snapshot_rejects_an_unsafe_source_url(self):
        snapshot = {"version": 1, "generated_at": "2026-12-13T21:00:00+03:30", "data": {
            "extracted_weekly_automatic.json": {
                "weekly_automatic": True,
                "events": [{"source_url": "javascript:alert(1)", "title_fa": "نمایشگاه"}],
            },
            "places_automatic.json": {"places": []},
            "museum_visits.json": {},
        }}
        with self.assertRaises(ValueError):
            validate_snapshot(snapshot)

    def test_a_fresh_source_enriches_existing_event_without_changing_id(self):
        base = dict(title_fa="آواز", venue_name="گالری الف",
                    starts_at="2026-12-12T20:30:00+00:00", ends_at="2026-12-18T20:29:00+00:00",
                    source_url="https://old.example/programme", also_sources=[],
                    venue_address=None, daily_hours=None, participants=[])
        fresh = dict(base, title_fa="نمایشگاه آواز", source_url="https://gallery.example/show",
                     source_tier=1, venue_address="تهران", ends_at="2026-12-19T20:29:00+00:00")
        items = [{"record": base, "dedupe_key": "existing", "corroborations": 0}]
        merge_automatic(items, [{"record": fresh, "dedupe_key": "new", "corroborations": 0}])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["dedupe_key"], "existing")
        self.assertEqual(items[0]["alias_keys"], ["new"])
        self.assertEqual(base["ends_at"], fresh["ends_at"])
        self.assertEqual(base["also_sources"], [fresh["source_url"]])

    def test_persian_ezafe_spellings_match(self):
        from run import comparable

        self.assertEqual(comparable("تونالیتهٔ مشت"), comparable("تونالیته‌ی مشت"))
        self.assertNotEqual(comparable("ماهی آزاد"), comparable("ماه آزاد"))

    def test_nominal_schedule_does_not_invent_invalid_hours(self):
        self.assertEqual(published_hours("همه روزه از ساعت ۱۰ صبح تا ۱۸ عصر"), ("10:00", "18:00"))
        with self.assertRaises(ValueError):
            published_hours("۱۰ صبح تا ۶ عصر")

    def test_niavaran_requires_an_explicit_official_notice(self):
        with patch("weekly_sources.PublicSite") as site:
            site.return_value.get.return_value = (
                '<a href="/detail/3969">موزه های این مجموعه تا اطلاع ثانوی تعطیل می باشد</a>'
            )
            result = niavaran_visit(date(2026, 12, 13))
            self.assertEqual(result["visit_checked"], "2026-12-13")
            self.assertEqual(result["source"], "https://niavaranmu.ir/detail/3969")
            site.return_value.get.return_value = '<a href="/detail/3969">خبر جدید موزه</a>'
            with self.assertRaises(ValueError):
                niavaran_visit(date(2026, 12, 13))

    def test_national_museum_uses_fresh_ministry_notice_when_its_site_is_blocked(self):
        article = HERITAGE_NEWS + "news/1405092301234/visitor-hours"
        listing = '<h3><a href="/news/1405092301234/visitor-hours">ساعت بازدید موزه ملی ایران</a></h3>'
        notice = (
            '<meta property="article:published_time" content="2026-12-14T05:10:00Z">'
            '<h1>ساعت بازدید موزه ملی ایران</h1>'
            '<div class="item-text" itemprop="articleBody">'
            '<p>ساعات بازدید از موزهٔ ملی ایران همه‌روزه از ساعت ۹ تا ۱۷ است.</p></div>'
        )
        with patch("weekly_sources.PublicSite") as site:
            site.side_effect = lambda url: self.fail_national_site(url, site.return_value)
            site.return_value.get.side_effect = lambda url: notice if url == article else listing
            result = national_visit(date(2026, 12, 14))
            self.assertEqual(result["source"], article)
            self.assertIn("09:00 تا 17:00", result["visit_note_fa"])
            notice = notice.replace("2026-12-14", "2026-10-14")
            with self.assertRaises(ValueError):
                national_visit(date(2026, 12, 14))

    @staticmethod
    def fail_national_site(url, alternative):
        if url == NATIONAL_MUSEUM:
            raise HTTPError(url, 403, "Forbidden", {}, None)
        return alternative

    def test_ministry_announcement_does_not_apply_to_the_entire_niavaran_complex(self):
        article = HERITAGE_NEWS + "news/1405092301234/visitor-notice"
        listing = '<h3><a href="/news/1405092301234/visitor-notice">تعطیلی بخشی از نیاوران</a></h3>'
        notice = (
            '<meta property="article:published_time" content="2026-12-14T05:10:00Z">'
            '<h1>موزه کتابخانه اختصاصی نیاوران تا اطلاع ثانوی تعطیل شد.</h1>'
        )
        with patch("weekly_sources.PublicSite") as site:
            def read(url):
                if url.startswith(NIAVARAN):
                    raise TimeoutError("Niavaran is temporarily unavailable")
                return notice if url == article else listing

            site.return_value.get.side_effect = read
            with self.assertRaises(ValueError):
                niavaran_visit(date(2026, 12, 14))
            notice = notice.replace("موزه کتابخانه اختصاصی نیاوران", "کاخ‌موزه‌های مجموعه نیاوران")
            result = niavaran_visit(date(2026, 12, 14))
            self.assertEqual(result["source"], article)
            self.assertIn("تا اطلاع بعدی", result["visit_note_fa"])

    def test_dated_programme_and_tiwall_card_filter(self):
        today = date(2026, 12, 13)
        self.assertTrue(calendar_window("2026-12-13", "2026-12-13", today))
        self.assertFalse(calendar_window("2026-12-12", "2026-12-12", today))
        self.assertFalse(calendar_window("2027-01-03", "2026-12-15", today))
        listing = """<a class='item-page' href="/p/play.2">
        <div><span class="fas fa-map-marker-alt"></span> تالار وحدت</div></a>
        <a href="/p/unrelated">Other link</a>"""
        self.assertEqual(list(tiwall_cards(listing)), [("play.2", "تالار وحدت")])


if __name__ == "__main__":
    unittest.main()
