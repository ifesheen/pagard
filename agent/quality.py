"""Deduplication and confidence scoring."""
import re

from normalize import clean

_TIER_BASE = {1: 0.8, 2: 0.7, 3: 0.5, 4: 0.4, 5: 0.3}


def key_text(text):
    t = clean(text) or ""
    t = re.sub(r"[^\w\s]", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def dedupe_key(record):
    day = (record.get("starts_at") or record.get("ends_at") or "")[:10]
    return "|".join([key_text(record.get("title_fa") or record.get("title_en")), key_text(record.get("venue_name")), day])


def confidence(record, corroborations=0, problems=()):
    """Score 0..1 from source tier, field completeness and independent agreement."""
    score = _TIER_BASE.get(record.get("source_tier", 3), 0.3)
    if record.get("starts_at") and record.get("ends_at"):
        score += 0.1
    if record.get("daily_hours"):
        score += 0.05
    if record.get("venue_address"):
        score += 0.05
    score += min(corroborations, 2) * 0.15
    if record.get("date_precision") == "month":
        score -= 0.15  # "sometime in Aban" is not a date anyone can plan around
    score -= 0.15 * len(problems)
    return max(0.0, min(1.0, round(score, 2)))


def review_state(score):
    return "auto_verified" if score >= 0.8 else "needs_review"
