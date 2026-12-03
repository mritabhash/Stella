"""Collect explicit birth inputs and render results from the existing natal tool."""
import re
from datetime import datetime, timezone

from fastapi import HTTPException
from pydantic import ValidationError

from .app import BirthRequest, natal

CHART = re.compile(r"birth\s*chart|natal|ascendant|janma\s*(?:kundali|chok)|jonmo\s*chok|জন্মছক|জন্মকুণ্ডলী|লগ্ন", re.I)
DASHA = re.compile(r"dasha|dosha period|দশা", re.I)
DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
CLOCK = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?:\s*(am|pm)\b)?", re.I)
DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
PROMPTS = ("For this birth calculation, please provide ", "এই জন্মগণনার জন্য দিন ")


def birth_reply(turns, language, places, token, events=None):
    # Reuse inputs only across our own consecutive clarification turns.
    start = len(turns) - 1
    while start >= 2 and turns[start-1].role == "assistant" and turns[start-1].content.startswith(PROMPTS) and turns[start-2].role == "user":
        start -= 2
    first = turns[start].content
    if not (CHART.search(first) or DASHA.search(first)):
        return None
    latest = turns[-1].content
    if start < len(turns)-1 and not (DATE.search(latest) or CLOCK.search(latest) or any(re.search(p[0], latest, re.I) for p in places.values())):
        return None
    message = " ".join(t.content for t in turns[start:] if t.role == "user").translate(DIGITS)
    bn = language != "en" or bool(re.search("[অ-হ]", message))
    dates = DATE.findall(message)
    clocks = CLOCK.findall(message)
    cities = [city for city,p in places.items() if re.search(p[0],message,re.I)]
    fields = (("জন্মতারিখ", "birth date (YYYY-MM-DD)", dates), ("জন্মসময়", "birth time (HH:MM)", clocks),
              ("জন্মস্থান", "birthplace (Kolkata, Dhaka, London or Sydney)", cities))
    missing = [b if bn else e for b,e,values in fields if len(values)!=1]
    if missing:
        return PROMPTS[int(bn)] + ", ".join(missing) + "."
    if re.search(r"approx|around|roughly|unknown|আনুমানিক|প্রায়",message,re.I):
        return "জন্মসময় আনুমানিক হলে লগ্ন ও দশার সীমা বদলাতে পারে।" if bn else "An approximate birth time can shift the ascendant and period boundaries. Please confirm the recorded time for this calculation."
    h, m, suffix = clocks[0]
    hour = int(h)
    if suffix and not 1 <= hour <= 12:
        return "Please check the birth time."
    if suffix:
        hour = hour % 12 + 12 * (suffix.lower() == "pm")
    _, lat, lon, zone = places[cities[0]]
    try:
        req = BirthRequest(date=dates[0], time=f"{hour:02}:{m}", latitude=lat, longitude=lon, timezone=zone)
        chart = natal("stella", req, token)
        if events is not None:
            events["X-Stella-Activity"]="astrology.chart.ready"
    except ValidationError:
        return "জন্মতারিখ ও সময়টি যাচাই করুন।" if bn else "Please check the birth date and local time (supported years 1900–2100)."
    except HTTPException as error:
        if error.status_code != 422:
            raise
        return str(error.detail)
    lines = [f"**{cities[0]} · {chart['local_time']}**"]
    if CHART.search(first):
        asc = chart["ascendant"]
        lines.append(f"{'লগ্ন' if bn else 'Ascendant'} · {asc['sign']} {asc['degree']:.2f}°")
        lines.extend(f"- {p['name']} · {p['sign']} {p['degree']:.2f}° · {'ভাব' if bn else 'house'} {p['house']}" for p in chart["planets"])
    if DASHA.search(first):
        d = chart["dasha"]
        lines.append(f"{'জন্মকালীন মহাদশা' if bn else 'Mahadasha at birth'} · {d['birth_lord']}")
        now = datetime.now(timezone.utc).isoformat()
        for period in d["periods"]:
            if period["visible_start"] <= now < period["end"]:
                sub = next(s for s in period["subperiods"] if s["start"] <= now < s["end"])
                lines.append(f"{'বর্তমান মহাদশা / অন্তর্দশা' if bn else 'Current Mahadasha / Antardasha'} · {period['lord']} / {sub['lord']} ({sub['start']} → {sub['end']})")
        lines.append(d["convention"])
    lines.append(chart["method"] + " · Swiss Ephemeris " + chart["engine_version"])
    if chart["historical_warning"]:
        lines.append(chart["historical_warning"])
    return "\n\n".join(lines)
