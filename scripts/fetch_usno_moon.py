"""Fetch the US Naval Observatory's moonrise, moonset, sunrise and sunset times for the benchmark cases.

The USNO API (aa.usno.navy.mil/api/rstt/oneday) uses the standard convention: the upper limb of the
body on the horizon, with standard refraction (34'), seen from the observer's place. Its times are
rounded to the minute. Each case keeps the events that fall on its local civil date. The answers are saved so the tests run offline:

    .venv/Scripts/python.exe scripts/fetch_usno_moon.py docs/development/evaluation/moon_rise_set_usno.json
"""
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

PLACES = {
    "Kolkata": (22.5726, 88.3639, "Asia/Kolkata"),
    "Siliguri": (26.7271, 88.3953, "Asia/Kolkata"),
    "Dhaka": (23.8103, 90.4125, "Asia/Dhaka"),
    "Chattogram": (22.3569, 91.7832, "Asia/Dhaka"),
    "Singapore": (1.3521, 103.8198, "Asia/Singapore"),
    "Tokyo": (35.6762, 139.6503, "Asia/Tokyo"),
    "Sydney": (-33.8688, 151.2093, "Australia/Sydney"),
    "London": (51.5074, -0.1278, "Europe/London"),
    "New York": (40.7128, -74.0060, "America/New_York"),
    "Tromsø": (69.6492, 18.9553, "Europe/Oslo"),
}
# Seasons, phases, historical and future dates. No date is a daylight-saving change day in any place.
DATES = ["1905-07-01", "1950-02-14", "1999-12-02", "2026-01-15", "2026-03-20", "2026-06-21",
         "2026-09-23", "2026-11-12", "2026-12-02", "2026-12-05", "2075-08-10", "2100-12-30"]


def utc_events(client, day, lat, lon):
    """Every rise and set on one UTC day, as UTC datetimes. The API takes only quarter-hour offsets,
    and historical local times such as Kolkata's +5:21:10 in 1905 are not, so days are asked for in UTC."""
    response = client.get("https://aa.usno.navy.mil/api/rstt/oneday",
                          params={"date": day.isoformat(), "coords": f"{lat},{lon}", "tz": 0})
    response.raise_for_status()
    data = response.json()["properties"]["data"]
    found = []
    for body, rows in (("moon", data.get("moondata", [])), ("sun", data.get("sundata", []))):
        for row in rows:
            if row["phen"] in ("Rise", "Set"):
                hour, minute = map(int, row["time"].split(":"))
                found.append((f"{body}{row['phen'].lower()}", datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)))
    time.sleep(0.3)
    return found


def main(output):
    cases = []
    with httpx.Client(timeout=60, trust_env=False) as client:
        for name, (lat, lon, zone) in PLACES.items():
            for text in DATES:
                day = date.fromisoformat(text)
                events = [e for offset in (-1, 0, 1) for e in utc_events(client, day + timedelta(days=offset), lat, lon)]
                local = {kind: sorted(when.isoformat() for k, when in events if k == kind and when.astimezone(ZoneInfo(zone)).date() == day)
                         for kind in ("moonrise", "moonset", "sunrise", "sunset")}
                cases.append(dict(place=name, date=text, latitude=lat, longitude=lon, timezone=zone, **local))
                print(name, text, local["moonrise"], local["moonset"], flush=True)
    Path(output).write_text(json.dumps(dict(
        source="US Naval Observatory, Astronomical Applications API v4, https://aa.usno.navy.mil/api/rstt/oneday",
        convention="upper limb on the horizon, standard refraction, observer's location; times in UTC, rounded to the minute",
        selection="events whose local time in the case's time zone falls on the case's civil date",
        retrieved=date.today().isoformat(), cases=cases), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
