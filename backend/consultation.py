"""Local profile-scoped Vimshottari consultations. State stores inputs, never asserted results."""
import hashlib
import re
from datetime import date as Date, datetime, time as Time
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .app import BirthRequest, natal
from .chart_chat import CLOCK, DIGITS


class BirthProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=60)
    date: Date
    time: Time | None = None
    place: str = Field(max_length=150)

    def revision(self):
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


class ConsultationState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile_id: str = Field(max_length=100)
    profile_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    topic: Literal["dasha"] = "dasha"
    birth_time_override: Time | None = None
    focus_year: int | None = Field(default=None, ge=1900, le=2250)


DASHA = re.compile(r"dasha|dasa\b|dosha period|dosha chol|দশা|planetary period|planetary cycle",re.I)
NEXT = re.compile(r"next year|আগামী বছর|পরের বছর|আগামী বছরে|পরের বছরে|agami boch[h]?or|porer boch[h]?or",re.I)
CHANGE = re.compile(r"when (?:does|will) (?:it|this|that) (?:change|end)|কবে (?:বদলাবে|শেষ)|কখন বদলাবে|kobe (?:bodlabe|shesh)|when is the next (?:change|period)",re.I)
CORRECT = re.compile(r"actually|correction|birth time|born at|জন্মসময়|জন্মসময়|জন্মের সময়|আসলে|jonmo shomoy",re.I)
OTHER = re.compile(r"\b(?:her|hers|his|our|their|mother|father|partner|wife|husband|compare|compatibility|wedding|muhurta)\b|মায়ের|মায়ের|বাবার|বিয়ে|বিয়ে|আমাদের|তার দশা|ওর দশা|\bbiye\b",re.I)
UNCERTAIN = re.compile(r"approx|around|roughly|unknown|between|আনুমানিক|প্রায়|প্রায়|জানি না",re.I)


def matching_place(place, places):
    # Accept a city with its known country qualifier. A different country's
    # namesake must never silently inherit the preset coordinates.
    countries = {"Kolkata":{"india","west bengal","ভারত","পশ্চিমবঙ্গ"},
                 "Dhaka":{"bangladesh","বাংলাদেশ"}, "Sydney":{"australia","nsw","new south wales"},
                 "London":{"england","uk","united kingdom"}}
    city, *qualifiers = [part.strip().casefold() for part in place.split(",")]
    for label, (aliases, lat, lon, zone) in places.items():
        if re.fullmatch(aliases,city,re.I) and all(q in countries.get(label,set()) for q in qualifiers):
            return label, lat, lon, zone
    return None


def corrected_clock(question):
    positive = re.split(r"[,;]?\s+(?:not|নয়|নয়)\s+", question, maxsplit=1, flags=re.I)[0]
    matches = CLOCK.findall(positive)
    if len(matches)!=1 or UNCERTAIN.search(question):
        return None
    h,m,ampm=matches[0]
    hour=int(h)
    if ampm:
        if not 1<=hour<=12:
            return None
        hour=hour%12 + (12 if ampm.casefold()=="pm" else 0)
    try:
        return Time(hour,int(m))
    except ValueError:
        return None


def consult(question, profile, state, language, token, places, *, now=None):
    """Return an evidenced reply and new local state, or None to pass to another route."""
    q=question.translate(DIGITS).strip()
    bn=language.startswith("bn") or bool(re.search("[\u0980-\u09ff]",q))
    same=state and state.profile_id==profile.id and state.profile_revision==profile.revision()
    explicit=bool(DASHA.search(q))
    correction=bool(same and (CORRECT.search(q) or CLOCK.fullmatch(q)))
    next_year=bool(NEXT.search(q))
    if OTHER.search(q) and re.search(r"chart|দশা|dasha|compatibility|wedding date|বিয়ের তারিখ|biye kobe",q,re.I):
        return ("এই আলোচনায় একটি প্রোফাইল ব্যবহার করা যায়। দুটি জন্মছক মিলিয়ে বিবাহের তারিখ যাচাই করার ব্যবস্থা এখনও প্রস্তুত নয়।" if bn else
                "Which person should I use? This chat has one shared profile. Comparing two charts and verifying a wedding date requires additional profiles and validated compatibility and Muhurta rules."),None
    if same and CORRECT.search(q) and not CLOCK.search(q):
        return ("কোন তথ্যটি বদলাতে চান? জন্মসময় সংশোধন করতে স্থানীয় সময়টি লিখুন।" if bn else
                "Which birth detail needs correcting? For a time correction, give the recorded local time. For a different birthplace or date, select the updated profile."),state
    if not (explicit or (same and (next_year or CHANGE.search(q) or correction))):
        return None
    if OTHER.search(q):
        return ("কার জন্মছক দেখতে চান? সংশ্লিষ্ট প্রোফাইলটি বেছে নিন।" if bn else
                "Which person should I use? Select their birth profile. This consultation calculates one person’s Dasha at a time."),None
    if explicit and not correction and (CLOCK.search(q) or re.search(r"\d{4}-\d{2}-\d{2}",q)):
        return None  # The explicit-input chart route validates this request.
    context=state.model_copy() if same else ConsultationState(profile_id=profile.id,profile_revision=profile.revision())
    location=matching_place(profile.place,places)
    if not location:
        return ("জন্মস্থানটি যাচাই করা যায়নি। বর্তমান শহরগুলি কলকাতা, ঢাকা, লন্ডন ও সিডনি।" if bn else
                "I can’t resolve this saved birthplace. The supported city presets are Kolkata, Dhaka, London and Sydney."),context
    city, lat, lon, zone=location
    local=ZoneInfo(zone)
    instant=(now or datetime.now(local)).astimezone(local)
    clock=context.birth_time_override or profile.time
    old=clock
    if correction:
        clock=corrected_clock(q)
        if clock:
            context.birth_time_override=clock
    if not clock or UNCERTAIN.search(q):
        return ("জন্মের নথিভুক্ত স্থানীয় সময়টি বলবেন? যেমন ১৮:৪০।" if bn else
                "What recorded local birth time should I use? Please give one time, such as 18:40."),context
    if next_year:
        context.focus_year=instant.year+1
    elif explicit and not correction:
        context.focus_year=None
    year=context.focus_year
    start=datetime(year,1,1,tzinfo=local) if year else instant
    end=datetime(year+1,1,1,tzinfo=local) if year else None

    def calculate(birth_time):
        req=BirthRequest(date=profile.date,time=birth_time,latitude=lat,longitude=lon,timezone=zone)
        return natal("stella",req,token)

    def intervals(chart):
        for major in chart["dasha"]["periods"]:
            for minor in major["subperiods"]:
                left=datetime.fromisoformat(minor["visible_start"]).astimezone(local)
                right=datetime.fromisoformat(minor["end"]).astimezone(local)
                if right>start and (left<end if end else left<=start):
                    yield f"{major['lord']} / {minor['lord']}",left,right
    try:
        chart=calculate(clock)
        periods=list(intervals(chart))
        previous=list(intervals(calculate(old))) if correction and old and old!=clock else []
    except ValidationError:
        return "The profile date or time is outside the supported calculation range.",None
    except HTTPException as exc:
        if exc.status_code==422:
            return str(exc.detail),None
        raise
    cutoff=lambda dt: dt.isoformat(timespec="minutes")
    lines=[f"**{profile.name} · {city}**",f"{profile.date} · {clock.strftime('%H:%M')} ({zone})"]
    if correction and old:
        prefix="এই আলোচনায় জন্মসময় পরিবর্তন" if bn else "Birth time changed for this consultation"
        lines.append(f"{prefix}: {old.strftime('%H:%M')} → {clock.strftime('%H:%M')}.")
        if previous:
            label="আগের হিসাবে" if bn else "Before correction"
            lines.append(f"{label}: {previous[0][0]} → {cutoff(previous[0][2])}.")
    label="মহাদশা / অন্তর্দশা" if bn else "Mahadasha / Antardasha"
    lines.append(f"**{label} · {year or instant.date()}**")
    lines.extend(f"- {lords} · {cutoff(left)} → {cutoff(right)}" for lords,left,right in periods)
    if CHANGE.search(q) and periods:
        label = "পরবর্তী অন্তর্দশা শুরু" if bn else "Next Antardasha boundary"
        lines.append(f"{label} · {cutoff(periods[0][2])} ({zone})")
    if not periods:
        lines.append("এই সময়টি গণনার আওতার বাইরে।" if bn else "This time is outside the calculated Dasha schedule.")
    lines.append("Swiss Ephemeris · Lahiri · Vimshottari · 365.25 " + ("দিন/বছর" if bn else "days/year"))
    return "\n\n".join(lines),context
