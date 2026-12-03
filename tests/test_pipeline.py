import os
import sys
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "agent"))
import normalize as nz  # noqa: E402
import quality  # noqa: E402
import run  # noqa: E402

NOW = datetime(2026, 10, 24, 9, 0, tzinfo=timezone.utc)  # 2 Aban 1405
SEED = os.path.join(HERE, "..", "data", "seed")


class NormalizeTests(unittest.TestCase):
    def test_hours_and_closed_days(self):
        rec, problems = nz.normalize(
            {"title_fa": "x", "venue_name_fa": "گالری", "source_url": "u",
             "date_end": "15 آبان", "hours": "11:00-19:00", "closed_days": ["شنبه", "یکشنبه"],
             "disciplines": ["painting"]},
            1405, NOW)
        self.assertEqual(rec["daily_hours"], {"from": "11:00", "to": "19:00"})
        self.assertEqual(rec["closed_weekdays"], [0, 1])
        self.assertEqual(rec["ends_at"], "2026-11-06T15:30:00+00:00")  # 19:00 Tehran
        self.assertEqual(problems, [])

    def test_persian_digit_hours(self):
        self.assertEqual(nz.parse_hours("۱۴ تا ۲۰"), {"from": "14:00", "to": "20:00"})

    def test_status(self):
        live, _ = nz.normalize({"title_fa": "x", "venue_name_fa": "v", "source_url": "u",
                                "date_start": "1 آبان", "date_end": "4 آبان"}, 1405, NOW)
        past, _ = nz.normalize({"title_fa": "x", "venue_name_fa": "v", "source_url": "u",
                                "date_start": "20 مهر", "date_end": "30 مهر"}, 1405, NOW)
        future, _ = nz.normalize({"title_fa": "x", "venue_name_fa": "v", "source_url": "u",
                                  "date_start": "10 آبان", "date_end": "12 آبان"}, 1405, NOW)
        self.assertEqual((live["status"], past["status"], future["status"]), ("live", "ended", "scheduled"))

    def test_bad_input_is_reported_not_guessed(self):
        _, problems = nz.normalize({"title_fa": "x", "date_end": "31 مهر 99999", "hours": "نامعلوم",
                                    "closed_days": ["روزی"], "disciplines": ["basket_weaving"]}, 1405, NOW)
        joined = " ".join(problems)
        for needle in ("hours", "weekday", "discipline", "venue", "source_url"):
            self.assertIn(needle, joined)

    def test_gregorian_source_dates(self):
        rec, problems = nz.normalize({"title_en": "x", "venue_name_en": "v", "source_url": "u",
                                      "date_end_iso": "2026-10-30", "disciplines": ["painting"]}, 1405, NOW)
        self.assertEqual(rec["ends_at"], "2026-10-30T20:29:00+00:00")  # 23:59 Tehran
        self.assertIn("no Persian title yet", problems)

    def test_missing_title_and_discipline_are_flagged(self):
        _, problems = nz.normalize({"venue_name_en": "v", "source_url": "u", "date_end": "5 آبان"}, 1405, NOW)
        self.assertIn("no title", problems)
        self.assertIn("discipline not stated", problems)

    def test_stored_title_keeps_half_space(self):
        rec, _ = nz.normalize({"title_fa": "صورت‌فلكی", "venue_name_fa": "v", "source_url": "u",
                               "date_end": "5 آبان"}, 1405, NOW)
        self.assertEqual(rec["title_fa"], "صورت‌فلکی")

    def test_arabic_letters_are_unified(self):
        self.assertEqual(nz.clean("علي كتاب"), "علی کتاب")


class QualityTests(unittest.TestCase):
    def test_dedupe_ignores_zwnj_and_arabic_letters(self):
        a = {"title_fa": "صورت‌فلکی", "venue_name": "گالری", "ends_at": "2026-10-27T00:00:00+00:00"}
        b = {"title_fa": "صورت فلكی", "venue_name": "گالری", "ends_at": "2026-10-27T10:00:00+00:00"}
        self.assertEqual(quality.dedupe_key(a), quality.dedupe_key(b))

    def test_corroboration_raises_confidence(self):
        rec = {"source_tier": 3, "ends_at": "x", "daily_hours": {}, "venue_address": "a"}
        self.assertGreater(quality.confidence(rec, 1), quality.confidence(rec, 0))


class AllSeedTests(unittest.TestCase):
    def test_every_stored_event_has_a_title_and_a_source_and_a_known_domain(self):
        import glob
        files = sorted(glob.glob(os.path.join(SEED, "extracted_*.json")))
        items = run.run_normalize(files, NOW)
        for it in items:
            r = it["record"]
            if "no title" in it["problems"]:
                continue  # these go to incomplete.json
            self.assertTrue(r["title_fa"] or r["title_en"])
            self.assertTrue(r["source_url"])
            self.assertIn(r["domain"], ("design", "visual_art", "experience", "music", "theater", "unknown"))

    def test_month_only_dates_never_auto_verify(self):
        import glob
        items = run.run_normalize(sorted(glob.glob(os.path.join(SEED, "extracted_*.json"))), NOW)
        monthly = [i for i in items if i["record"]["date_precision"] == "month"]
        self.assertTrue(monthly)
        self.assertTrue(all(i["review"] == "needs_review" for i in monthly))

    def test_month_programme_covers_the_whole_month(self):
        rec, problems = nz.normalize({"title_fa": "x", "venue_name_fa": "v", "source_url": "u",
                                      "date_month": "آذر", "disciplines": ["drama"]}, 1405, NOW)
        self.assertEqual(rec["date_precision"], "month")
        self.assertEqual(rec["status"], "scheduled")
        self.assertTrue(rec["starts_at"].startswith("2026-11-21"))  # 1 Azar 00:00 Tehran
        self.assertEqual(rec["domain"], "theater")

    def test_conflicts_never_auto_verify(self):
        import glob
        items = run.run_normalize(sorted(glob.glob(os.path.join(SEED, "extracted_*.json"))), NOW)
        for it in items:
            if "sources disagree, see notes" in it["problems"]:
                self.assertEqual(it["review"], "needs_review")


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.items = run.run_normalize(
            [os.path.join(SEED, "extracted_asriran_1405-07-30.json"),
             os.path.join(SEED, "extracted_tehran_design_week_1404.json")], NOW)

    def test_counts(self):
        self.assertEqual(len(self.items), 11)
        self.assertEqual(sum(1 for i in self.items if i["record"]["status"] == "live"), 10)

    def test_design_week_is_ended_and_in_design_domain(self):
        dw = [i for i in self.items if i["record"]["title_en"] == "Tehran Design Week 2025"][0]
        self.assertEqual(dw["record"]["status"], "ended")
        self.assertEqual(dw["record"]["domain"], "design")
        self.assertTrue(dw["record"]["starts_at"].startswith("2025-11-10"))  # 11 Nov 00:00 Tehran = 10 Nov UTC

    def test_single_source_media_events_are_never_auto_verified(self):
        # A media roundup alone is not enough; only a second independent source can lift it.
        weekly = [i for i in self.items if "asriran" in i["record"]["source_url"] and not i["corroborations"]]
        self.assertTrue(weekly)
        self.assertTrue(all(i["review"] == "needs_review" for i in weekly))


if __name__ == "__main__":
    unittest.main()
