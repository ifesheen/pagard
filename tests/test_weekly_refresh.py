import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
from run import merge_automatic
from weekly_refresh import combine, validate_snapshot
from weekly_sources import calendar_window, niavaran_visit, published_hours, tiwall_cards


class WeeklyRefreshTests(unittest.TestCase):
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
