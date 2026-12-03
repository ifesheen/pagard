"""LLM extraction step: free text (article, event page, poster OCR) -> raw event dicts.

Uses the Claude Messages API with a forced tool call so the output is always
structured. Standard library only. Needs ANTHROPIC_API_KEY. NOTE: this module
has not been run against the live API yet (no key was available when it was written).
"""
import json
import os
import urllib.request

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("EXTRACT_MODEL", "claude-haiku-5-5")

SYSTEM = """You extract art and design events in Tehran from Persian text.
Rules:
- Copy facts only. Never guess a date, venue, address or hour that the text does not state.
- Keep Jalali dates exactly as written (for example "5 آبان" or "24 مهر 1405"). Do not convert them.
- If the text says only "until X", leave date_start empty.
- "closed_days" lists weekday names in Persian, for example ["شنبه", "یکشنبه"].
- Use these discipline slugs only: graphic_design, product_design, furniture_design, fashion,
  interior_design, architecture, typography, illustration, ux_digital, painting, sculpture,
  calligraphy, drawing, photography. Use an empty list when the text does not say.
- Put anything odd or contradictory in "notes" instead of resolving it silently.
- Skip items that are not events (news about past events, obituaries, opinion pieces)."""

EVENT_PROPS = {
    "title_fa": {"type": "string"},
    "title_en": {"type": "string"},
    "type": {"type": "string", "enum": [
        "exhibition", "opening", "talk", "workshop", "festival",
        "fair", "open_call", "competition", "studio_visit", "other"]},
    "venue_name_fa": {"type": "string"},
    "venue_name_en": {"type": "string"},
    "venue_address": {"type": "string"},
    "date_start": {"type": "string"},
    "date_end": {"type": "string"},
    "opening_date": {"type": "string"},
    "hours": {"type": "string"},
    "closed_days": {"type": "array", "items": {"type": "string"}},
    "disciplines": {"type": "array", "items": {"type": "string"}},
    "participants": {"type": "array", "items": {"type": "string"}},
    "price": {"type": "string", "enum": ["free", "paid", "unknown"]},
    "notes": {"type": "string"},
}

TOOL = {
    "name": "record_events",
    "description": "Record every event found in the text.",
    "input_schema": {
        "type": "object",
        "properties": {"events": {"type": "array", "items": {
            "type": "object", "properties": EVENT_PROPS, "required": ["title_fa", "type"]}}},
        "required": ["events"],
    },
}


def extract(text, source_url, published=None, api_key=None):
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    body = {
        "model": MODEL,
        "max_tokens": 4096,
        "system": SYSTEM,
        "tools": [TOOL],
        "tool_choice": {"type": "tool", "name": "record_events"},
        "messages": [{"role": "user", "content":
                      "Source: %s\nPublished: %s\n\n%s" % (source_url, published or "unknown", text)}],
    }
    req = urllib.request.Request(
        API_URL, data=json.dumps(body).encode("utf-8"),
        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        payload = json.load(resp)
    events = []
    for block in payload.get("content", []):
        if block.get("type") == "tool_use" and block.get("name") == "record_events":
            events = block["input"].get("events", [])
    for e in events:
        e["source_url"] = source_url
        e.setdefault("source_published", published)
    return events
