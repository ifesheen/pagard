import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
import jalali  # noqa: E402


class JalaliTests(unittest.TestCase):
    def test_known_anchors(self):
        # Nowruz dates and dates confirmed by the sources.
        self.assertEqual(jalali.jalali_to_date(1405, 1, 1), date(2026, 3, 21))
        self.assertEqual(jalali.jalali_to_date(1404, 1, 1), date(2025, 3, 21))
        self.assertEqual(jalali.jalali_to_date(1404, 8, 20), date(2025, 11, 11))
        self.assertEqual(jalali.jalali_to_date(1405, 8, 1), date(2026, 10, 23))

    def test_weekday_matches_source(self):
        # The weekly roundup says 1 Aban 1405 is a Friday (Python: Friday == 4).
        self.assertEqual(jalali.jalali_to_date(1405, 8, 1).weekday(), 4)
        self.assertEqual(jalali.jalali_to_date(1405, 8, 15).weekday(), 4)

    def test_roundtrip(self):
        d = date(2020, 1, 1)
        while d < date(2032, 1, 1):
            self.assertEqual(jalali.jalali_to_date(*jalali.date_to_jalali(d)), d)
            d = date.fromordinal(d.toordinal() + 1)

    def test_leap_year_esfand(self):
        self.assertEqual(jalali.month_length(1403, 12), 30)
        self.assertEqual(jalali.month_length(1404, 12), 29)

    def test_parse_persian_digits(self):
        self.assertEqual(jalali.parse_persian_date("۲۴ مهر ۱۴۰۵"), date(2026, 10, 16))
        self.assertEqual(jalali.parse_persian_date("5 آبان", default_year=1405), date(2026, 10, 27))
        self.assertIsNone(jalali.parse_persian_date("5 آبان"))
        self.assertIsNone(jalali.parse_persian_date("بدون تاریخ"))

    def test_tehran_to_utc(self):
        dt = jalali.tehran_dt(date(2026, 10, 23), "16:00")
        self.assertEqual((dt.hour, dt.minute), (12, 30))


if __name__ == "__main__":
    unittest.main()
