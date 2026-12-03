"""Jalali <-> Gregorian conversion and Persian date/time parsing (stdlib only).

Conversion follows the 33-year-cycle break table used by jalaali-js, valid for
Jalali years 1178..1633.
"""
import re
from datetime import date, datetime, time, timedelta, timezone

_BREAKS = [-61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210, 1635, 2060,
           2097, 2192, 2262, 2324, 2394, 2456, 3178]

# Iran has no DST since 2022, so Tehran is a fixed UTC+03:30.
TEHRAN = timezone(timedelta(hours=3, minutes=30))

MONTHS = {
    "فروردین": 1, "اردیبهشت": 2, "خرداد": 3, "تیر": 4, "مرداد": 5, "شهریور": 6,
    "مهر": 7, "آبان": 8, "ابان": 8, "آذر": 9, "اذر": 9, "دی": 10, "بهمن": 11, "اسفند": 12,
}
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def to_ascii_digits(text):
    return text.translate(_DIGITS)


def _div(a, b):
    return a // b


def _jal_cal(jy):
    """Return (leap, gy, march) for Jalali year jy."""
    if jy < _BREAKS[0] or jy >= _BREAKS[-1]:
        raise ValueError("Invalid Jalali year %d" % jy)
    bl = len(_BREAKS)
    gy = jy + 621
    leap_j = -14
    jp = _BREAKS[0]
    jump = 0
    for i in range(1, bl):
        jm = _BREAKS[i]
        jump = jm - jp
        if jy < jm:
            break
        leap_j += _div(jump, 33) * 8 + _div(jump % 33, 4)
        jp = jm
    n = jy - jp
    leap_j += _div(n, 33) * 8 + _div(n % 33 + 3, 4)
    if jump % 33 == 4 and jump - n == 4:
        leap_j += 1
    leap_g = _div(gy, 4) - _div((_div(gy, 100) + 1) * 3, 4) - 150
    march = 20 + leap_j - leap_g
    if jump - n < 6:
        n = n - jump + _div(jump + 4, 33) * 33
    leap = (((n + 1) % 33) - 1) % 4
    if leap == -1:
        leap = 4
    return leap, gy, march


def is_leap(jy):
    return _jal_cal(jy)[0] == 0


def month_length(jy, jm):
    if jm <= 6:
        return 31
    if jm <= 11:
        return 30
    return 30 if is_leap(jy) else 29


def jalali_to_date(jy, jm, jd):
    if not (1 <= jm <= 12) or not (1 <= jd <= month_length(jy, jm)):
        raise ValueError("Invalid Jalali date %s-%s-%s" % (jy, jm, jd))
    _, gy, march = _jal_cal(jy)
    return date(gy, 3, march) + timedelta(days=_days_before_month(jm) + jd - 1)


def _days_before_month(jm):
    return (jm - 1) * 31 if jm <= 7 else 6 * 31 + (jm - 7) * 30


def date_to_jalali(d):
    jy = d.year - 621
    for cand in (jy, jy + 1, jy - 1):
        start = jalali_to_date(cand, 1, 1)
        nxt = jalali_to_date(cand + 1, 1, 1)
        if start <= d < nxt:
            doy = (d - start).days
            jm = 1
            while jm < 12 and doy >= month_length(cand, jm):
                doy -= month_length(cand, jm)
                jm += 1
            return cand, jm, doy + 1
    raise ValueError("date out of range")


_DATE_RE = re.compile(r"(\d{1,2})\s+([^\s\d]+)(?:\s+(\d{4}))?")


def parse_persian_date(text, default_year=None):
    """Parse '24 مهر 1405' (Persian or ASCII digits) into a Gregorian date.

    Returns None when the text holds no recognisable date. When the year is
    missing, default_year must be given.
    """
    t = to_ascii_digits(text).replace("‌", " ")
    for m in _DATE_RE.finditer(t):
        day, month_name, year = m.group(1), m.group(2), m.group(3)
        month = MONTHS.get(month_name)
        if not month:
            continue
        jy = int(year) if year else default_year
        if jy is None:
            return None
        return jalali_to_date(jy, month, int(day))
    return None


def tehran_dt(d, hhmm):
    """Combine a date and 'HH:MM' in Tehran time, return an aware UTC datetime."""
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.combine(d, time(h, m), tzinfo=TEHRAN).astimezone(timezone.utc)
