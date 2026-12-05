"""Rise and set times against independent references (P1-ASTRO-001). Both reference files are kept in
docs/development/evaluation so these tests run offline; see moon_rise_set_usno.json for how they were read."""
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from backend.engine import calculate

EVALUATION = Path(__file__).resolve().parents[2] / "docs/development/evaluation"
USNO = json.loads((EVALUATION / "moon_rise_set_usno.json").read_text(encoding="utf-8"))["cases"]
DRIK = json.loads((EVALUATION / "moon_rise_set_drik.json").read_text(encoding="utf-8"))["cases"]
KINDS = ("moonrise", "moonset", "sunrise", "sunset")


@pytest.mark.parametrize("case", USNO, ids=lambda c: f"{c['place']}-{c['date']}")
def test_standard_rise_and_set_agree_with_the_naval_observatory(case):
    # The USNO rounds to the minute (up to 30 s). Outside the Arctic the remaining difference is a few
    # seconds; near the pole the Sun and Moon cross the horizon slowly, so the same small difference in
    # refraction takes longer.
    tolerance = 45 if abs(case["latitude"]) < 60 else 90
    result = calculate(date.fromisoformat(case["date"]), case["latitude"], case["longitude"], case["timezone"])
    for kind in KINDS:
        mine, reference = result["events"][kind], case[kind]
        assert (mine is None) == (not reference), (kind, mine, reference)
        if mine:
            seconds = min(abs((datetime.fromisoformat(mine) - datetime.fromisoformat(r)).total_seconds()) for r in reference)
            assert seconds <= tolerance, (kind, mine, reference)


@pytest.mark.parametrize("case", DRIK, ids=lambda c: c["place"])
def test_the_panjika_moon_convention_reproduces_drik_panchang(case):
    result = calculate(date.fromisoformat(case["date"]), case["latitude"], case["longitude"], case["timezone"])
    moon = result["panjika_moon"]
    assert "centre" in moon["convention"] and "without refraction" in moon["convention"]
    for kind in ("moonrise", "moonset"):
        mine = datetime.fromisoformat(moon[kind])
        published = datetime.fromisoformat(case[kind]).replace(tzinfo=mine.tzinfo)
        assert abs((mine - published).total_seconds()) <= 45, (kind, moon[kind], case[kind])
    # The standard times are unchanged, and differ from Drik's by minutes, not by an error.
    assert result["events"]["moonrise"] != moon["moonrise"]


def test_astras_london_case_is_a_difference_of_convention():
    result = calculate(date(2026, 11, 12), 51.5074, -0.1278, "Europe/London")
    assert result["events"]["moonrise"][11:16] == "10:59" and result["events"]["moonset"][11:16] == "17:41"
    assert result["panjika_moon"]["moonrise"][11:16] == "11:07" and result["panjika_moon"]["moonset"][11:16] == "17:33"


def test_a_moonrise_after_midnight_belongs_to_the_panjika_day_not_the_civil_day():
    result = calculate(date(2026, 12, 2), 35.6762, 139.6503, "Asia/Tokyo")
    assert result["events"]["moonrise"] is None
    assert result["panjika_moon"]["moonrise"].startswith("2026-12-03T00:52")
    assert result["panjika_moon"]["day_start"] < result["panjika_moon"]["moonrise"] < result["panjika_moon"]["day_end"]


def test_without_a_sunrise_there_is_no_panjika_day_to_place_the_moon_in():
    result = calculate(date(2026, 12, 20), 69.6492, 18.9553, "Europe/Oslo")
    assert result["events"]["sunrise"] is None and result["panjika_moon"] is None
