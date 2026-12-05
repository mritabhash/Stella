"""Collect explicit birth inputs and render results from the existing natal tool."""
import re
from datetime import datetime, timezone

from fastapi import HTTPException
from pydantic import ValidationError

from .app import BirthRequest, natal
from .places import clean, familiar_cities, search
from .dates import DATE_REASONS, normalise as read_dates, question as date_question

CHART = re.compile(r"birth\s*chart|natal|ascendant|janma\s*(?:kundali|chok)|jonmo\s*chok|জন্মছক|জন্মকুণ্ডলী|লগ্ন", re.I)
DASHA = re.compile(r"dasha|dosha period|দশা", re.I)
DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
CLOCK = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?:\s*(am|pm)\b)?", re.I)
PROMPTS = ("For this birth calculation, please provide ", "এই জন্মগণনার জন্য দিন ")


PLACE_MARKER = re.compile(r"(?:\bborn in\s+|\bbirthplace\s*[:=]\s*|জন্মস্থান\s*[:=]\s*)(.+)", re.I)


def place_query(text):
    match = PLACE_MARKER.search(text)
    if match:
        value = re.split(r"\s+(?:on|at)\s+|\s+\d|[;!?।]", match[1], maxsplit=1, flags=re.I)[0]
        return value.strip(" ,.")


def place_choices(query):
    if not query or len(query)>150:
        return []
    matches = [p for p in search(query) if p["exact"]]
    if "," in query:
        canonical = query.split(",",1)[0].strip().casefold()
        named = [p for p in matches if p["name"].casefold()==canonical]
        if named:
            return named
    return matches


def birth_reply(turns, language, places, token, events=None):
    # Reuse inputs only across our own consecutive clarification turns.
    start = len(turns) - 1
    while start >= 2 and turns[start-1].role == "assistant" and turns[start-1].content.startswith(PROMPTS) and turns[start-2].role == "user":
        start -= 2
    first = turns[start].content
    if not (CHART.search(first) or DASHA.search(first)):
        return None
    asked = [t.content for t in turns[start:] if t.role=="user"]
    read = [read_dates(text) for text in asked]
    # A night time after midnight in a reply belongs with the date given earlier, so read it knowing that.
    if any(DATE.search(text) for text, _ in read[:-1]):
        read[-1] = read_dates(asked[-1], dated=True)
    inputs = [text for text, _ in read]
    latest = inputs[-1]
    message = " ".join(inputs)
    bn = language != "en" or bool(re.search("[অ-হ]", message))
    # Ask about a date or time in the latest message that could be read more than one way.
    # Earlier ones were asked about already; the answer supplies the field instead.
    unsettled = read[-1][1]
    if unsettled:
        field = (("জন্মতারিখ", "birth date") if unsettled[0].reason in DATE_REASONS else ("জন্মসময়", "birth time"))[int(not bn)]
        return PROMPTS[int(bn)] + field + ". " + date_question(unsettled, bn)
    query = None
    for index, text in enumerate(inputs):
        marked = place_query(text)
        if marked:
            query = marked
        elif index and not DATE.search(text) and not CLOCK.search(text):
            if place_choices(text):
                query = text
            elif index==len(inputs)-1:
                return None
    # A date or time in the latest reply replaces an earlier one, so an answer to a question settles it.
    dates = DATE.findall(latest) or DATE.findall(message)
    clocks = CLOCK.findall(latest) or CLOCK.findall(message)
    mentioned = {city for _, _, city in familiar_cities(clean("। ".join(inputs)), places)}
    # A doubtful mention is asked about, even beside a clear one.
    cities = [] if None in mentioned else list(mentioned)
    if query:
        choices = place_choices(query)
        if len(choices)!=1:
            prompt = "জন্মস্থান (শহর, অঞ্চল, দেশ)" if bn else "birthplace (city, region, country)"
            labels = [", ".join(filter(None,(p["name"],p["region"],p["country"]))) for p in choices[:5]]
            return PROMPTS[int(bn)] + prompt + "." + ("\n" + "\n".join(labels) if labels else "")
        location = choices[0]
        cities = [location["name"]]
        lat, lon, zone = location["lat"], location["lon"], location["zone"]
    elif len(cities)==1:
        _, lat, lon, zone = places[cities[0]]
    fields = (("জন্মতারিখ", "birth date (YYYY-MM-DD)", dates), ("জন্মসময়", "birth time (HH:MM)", clocks),
              ("জন্মস্থান", "birthplace (city, region or country)", cities))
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
