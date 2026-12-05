"""Local profile-scoped Vimshottari consultations. State stores inputs, never asserted results."""
import hashlib
import re
from datetime import date as Date, datetime, time as Time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .app import BirthRequest, natal
from .places import QUALIFIERS
from .chart_chat import CLOCK
from .dates import TIME_REASONS, bengali_date, normalise as read_dates, question as date_question
from .planner import explicit_plan


class BirthProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=60)
    date: Date
    time: Time | None = None
    place: str = Field(max_length=150)
    relationship: Literal["self","mother","father","partner","sister","brother","child"] | None = None
    place_id: int | None = Field(default=None, gt=0)
    time_precision: Literal["exact","approximate","unknown","range"] = "exact"
    time_end: Time | None = None
    fold: Literal[0,1] | None = None

    def revision(self):
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


class ConsultationState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile_id: str = Field(max_length=100)
    profile_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    topic: Literal["chart","dasha"] = "dasha"
    birth_time_override: Time | None = None
    focus_year: int | None = Field(default=None, ge=1900, le=2250)


UNCERTAIN = re.compile(r"approx|around|roughly|unknown|between|আনুমানিক|প্রায়|প্রায়|জানি না",re.I)


def matching_place(place, places):
    # Accept a city with its known country qualifier. A different country's
    # namesake must never silently inherit the preset coordinates.
    city, *qualifiers = [part.strip().casefold() for part in place.split(",")]
    for label, (aliases, lat, lon, zone) in places.items():
        if re.fullmatch(aliases,city,re.I) and all(q in QUALIFIERS.get(label,()) for q in qualifiers):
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


def consult(question, profile, state, language, token, places, *, now=None, plan=None):
    """Return an evidenced reply and new local state, or None to pass to another route."""
    # The profile has a birth date, so a night time after midnight is read knowing that.
    q,unsettled=read_dates(question,dated=True)
    q=q.strip()
    bn=language.startswith("bn") or bool(re.search("[\u0980-\u09ff]",q))
    same=state and state.profile_id==profile.id and state.profile_revision==profile.revision()
    plan=plan or explicit_plan(q,bool(same))
    if plan is None:
        return None
    explicit="dasha" in plan.tasks or "chart" in plan.tasks
    correction=bool(same and plan.action=="correct_time")
    next_year=plan.action=="next_year"
    if same and plan.action=="correct_other":
        return ("কোন তথ্যটি বদলাতে চান? জন্মসময় সংশোধন করতে স্থানীয় সময়টি লিখুন।" if bn else
                "Which birth detail needs correcting? For a time correction, give the recorded local time. For a different birthplace or date, select the updated profile."),state
    if not (explicit or (same and (next_year or plan.action=="boundary" or correction))):
        return None
    if plan.person in ("other","multiple"):
        return ("কার জন্মছক দেখতে চান? সংশ্লিষ্ট প্রোফাইলটি বেছে নিন।" if bn else
                "Which person should I use? Select their birth profile. This consultation calculates one person’s Dasha at a time."),None
    if explicit and not correction and (CLOCK.search(q) or re.search(r"\d{4}-\d{2}-\d{2}",q)):
        return None  # The explicit-input chart route validates this request.
    context=state.model_copy() if same else ConsultationState(profile_id=profile.id,profile_revision=profile.revision())
    context.topic="chart" if plan.tasks==["chart"] else "dasha"
    from .places import resolve
    location=resolve(profile.place_id) if profile.place_id else matching_place(profile.place,places)
    if not location:
        return ("জন্মস্থানটি যাচাই করা যায়নি। প্রোফাইলে জন্মস্থান খুঁজে সঠিক জায়গাটি বেছে নিন।" if bn else
                "Please select this birthplace from the local place search when saving a profile."),context
    city, lat, lon, zone=location
    local=ZoneInfo(zone)
    instant=(now or datetime.now(local)).astimezone(local)
    clock=context.birth_time_override or (profile.time if profile.time_precision == "exact" else None)
    old=clock
    if correction:
        unclear=[item for item in unsettled if item.reason in TIME_REASONS]
        if unclear and unclear[0].reason=="which date":
            # A correction changes only the time; the profile's date is the user's to change.
            day=Date.fromisoformat(str(profile.date))
            after=day+timedelta(days=1)
            clock=unclear[0].choices[0]
            return ((f"প্রোফাইলে জন্মতারিখ {bengali_date(day)}। {unclear[0].original} যদি এই তারিখেই হয়, সময়টি ২৪ ঘণ্টায় লিখুন, যেমন {clock}। "
                     f"যদি {bengali_date(day)} দিবাগত রাত হয়, অর্থাৎ {bengali_date(after)}, তাহলে প্রোফাইলে জন্মতারিখটি বদলান।") if bn else
                    (f"The profile's birth date is {day.day} {day:%B %Y}. If the birth was at {clock} on that date, write the time as {clock}. "
                     f"If it was the night after, {after.day} {after:%B %Y}, change the birth date in the profile.")),context
        if unclear:
            return date_question(unclear,bn),context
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
        req=BirthRequest(date=profile.date,time=birth_time,latitude=lat,longitude=lon,timezone=zone,fold=profile.fold)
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
        previous_chart=calculate(old) if correction and old and old!=clock else None
        previous=list(intervals(previous_chart)) if previous_chart else []
    except ValidationError:
        return "The profile date or time is outside the supported calculation range.",None
    except HTTPException as exc:
        if exc.status_code==422:
            return str(exc.detail),context
        raise
    cutoff=lambda dt: dt.isoformat(timespec="minutes")
    lines=[f"**{profile.name} · {city}**",f"{profile.date} · {clock.strftime('%H:%M')} ({zone})"]
    if correction and old:
        prefix="এই আলোচনায় জন্মসময় পরিবর্তন" if bn else "Birth time changed for this consultation"
        lines.append(f"{prefix}: {old.strftime('%H:%M')} → {clock.strftime('%H:%M')}.")
        if previous:
            label="আগের হিসাবে" if bn else "Before correction"
            lines.append(f"{label}: {previous[0][0]} → {cutoff(previous[0][2])}.")
        if previous_chart:
            before,after=previous_chart["ascendant"],chart["ascendant"]
            lines.append(f"{'লগ্ন' if bn else 'Ascendant'} · {before['sign']} {before['degree']:.2f}° → {after['sign']} {after['degree']:.2f}°")
    label="মহাদশা / অন্তর্দশা" if bn else "Mahadasha / Antardasha"
    if context.topic=="dasha":
        lines.append(f"**{label} · {year or instant.date()}**")
        lines.extend(f"- {lords} · {cutoff(left)} → {cutoff(right)}" for lords,left,right in periods)
    if "chart" in plan.tasks:
        asc=chart["ascendant"]
        lines.append(f"{'লগ্ন' if bn else 'Ascendant'} · {asc['sign']} {asc['degree']:.2f}°")
        lines.extend(f"- {p['name']} · {p['sign']} {p['degree']:.2f}° · {'ভাব' if bn else 'house'} {p['house']}" for p in chart["planets"])
    if plan.action=="boundary" and periods:
        label = "পরবর্তী অন্তর্দশা শুরু" if bn else "Next Antardasha boundary"
        lines.append(f"{label} · {cutoff(periods[0][2])} ({zone})")
    if not periods:
        lines.append("এই সময়টি গণনার আওতার বাইরে।" if bn else "This time is outside the calculated Dasha schedule.")
    if chart["historical_warning"]:
        lines.append(chart["historical_warning"])
    lines.append("Swiss Ephemeris · Lahiri · Vimshottari · 365.25 " + ("দিন/বছর" if bn else "days/year"))
    return "\n\n".join(lines),context
