"""Drik daily limbs. No festival, regional calendar or ritual rules are inferred."""
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from threading import RLock
from zoneinfo import ZoneInfo
import hashlib
import json
import math
import swisseph as swe
import tzdata

EPHE = Path(__file__).parent / 'ephe'
LOCK = RLock()  # Swiss Ephemeris configuration is process-global.
TITHI = ['Pratipada','Dvitiya','Tritiya','Chaturthi','Panchami','Shashthi','Saptami','Ashtami','Navami','Dashami','Ekadashi','Dvadashi','Trayodashi','Chaturdashi']
NAKSHATRA = ['Ashwini','Bharani','Krittika','Rohini','Mrigashira','Ardra','Punarvasu','Pushya','Ashlesha','Magha','Purva Phalguni','Uttara Phalguni','Hasta','Chitra','Swati','Vishakha','Anuradha','Jyeshtha','Mula','Purva Ashadha','Uttara Ashadha','Shravana','Dhanishtha','Shatabhisha','Purva Bhadrapada','Uttara Bhadrapada','Revati']
YOGA = ['Vishkambha','Priti','Ayushman','Saubhagya','Shobhana','Atiganda','Sukarma','Dhriti','Shula','Ganda','Vriddhi','Dhruva','Vyaghata','Harshana','Vajra','Siddhi','Vyatipata','Variyana','Parigha','Shiva','Siddha','Sadhya','Shubha','Shukla','Brahma','Indra','Vaidhriti']
KARANA = ['Bava','Balava','Kaulava','Taitila','Gara','Vanija','Vishti']
WIDTHS = dict(tithi=12, nakshatra=360/27, yoga=360/27, karana=6)

def name_for(kind, index):
    if kind == 'tithi':
        if index == 14: return 'Purnima'
        if index == 29: return 'Amavasya'
        return ('Shukla ' if index < 15 else 'Krishna ') + TITHI[index % 15]
    if kind == 'nakshatra': return NAKSHATRA[index]
    if kind == 'yoga': return YOGA[index]
    if index == 0: return 'Kimstughna'
    if index >= 57: return ['Shakuni','Chatushpada','Naga'][index-57]
    return KARANA[(index-1) % 7]

def julian(dt):
    d = dt.astimezone(timezone.utc)
    return swe.utc_to_jd(d.year,d.month,d.day,d.hour,d.minute,d.second+d.microsecond/1e6)[1]

def instant(jd):
    y,m,d,h,minute,second = swe.jdut1_to_utc(jd)
    return datetime(y,m,d,h,minute,tzinfo=timezone.utc) + timedelta(seconds=second)

def position(jd, body, sidereal=False):
    value, flags = swe.calc_ut(jd,body,swe.FLG_SWIEPH | (swe.FLG_SIDEREAL if sidereal else 0))
    if not flags & swe.FLG_SWIEPH:
        raise RuntimeError('Swiss ephemeris data unavailable; fallback calculations are disabled.')
    return value[0]

@lru_cache(maxsize=1)
def verified_manifest():
    manifest = json.loads((EPHE/'manifest.json').read_text())
    for item in manifest['files']:
        if hashlib.sha256((EPHE/item['file']).read_bytes()).hexdigest() != item['sha256']:
            raise RuntimeError('Ephemeris checksum mismatch.')
    return manifest

def phase(jd, kind):
    sidereal = kind in ('nakshatra','yoga')
    moon = position(jd,swe.MOON,sidereal)
    if kind == 'nakshatra': return moon
    sun = position(jd,swe.SUN,sidereal)
    return ((moon+sun) if kind == 'yoga' else (moon-sun)) % 360

def intervals(start, end, kind, zone):
    """Unwrap prograde Sun/Moon phases in 1-hour steps; bisect each boundary.

    Three-day margins contain every daily limb interval. Actual interval limits
    are retained separately from the civil-day display clipping.
    """
    width = WIDTHS[kind]
    left = start-3
    angle = phase(left,kind)
    unwrapped = angle
    boundaries = []
    while left < end+3:
        right = left+1/24
        next_angle = phase(right,kind)
        advance = (next_angle-angle+180)%360-180
        if not 0 < advance < width:
            raise RuntimeError('Unexpected phase motion; interval search cannot continue.')
        target = (math.floor(unwrapped/width)+1)*width
        if unwrapped+advance >= target:
            lo,hi = left,right
            for _ in range(30):
                mid = (lo+hi)/2
                progress = (phase(mid,kind)-angle+180)%360-180
                if unwrapped+progress < target: lo=mid
                else: hi=mid
            boundaries.append(((lo+hi)/2, round(target/width)%round(360/width)))
        unwrapped += advance
        left,angle = right,next_angle
    result = []
    for (a,index),(b,_) in zip(boundaries,boundaries[1:]):
        if b <= start or a >= end: continue
        result.append(dict(index=index,name=name_for(kind,index),
            start=instant(a).astimezone(zone).isoformat(),end=instant(b).astimezone(zone).isoformat(),
            fraction_start=max(0,(a-start)/(end-start)),fraction_end=min(1,(b-start)/(end-start))))
    if not result or result[0]['fraction_start'] != 0 or result[-1]['fraction_end'] != 1:
        raise RuntimeError('Incomplete interval coverage.')
    return result

def calculate(day: date, latitude: float, longitude: float, timezone_name: str):
    with LOCK:
        manifest = verified_manifest()
        swe.set_ephe_path(str(EPHE.resolve()))
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        zone = ZoneInfo(timezone_name)
        midnight = datetime.combine(day,time(),zone)
        tomorrow = datetime.combine(day+timedelta(days=1),time(),zone)
        start,end = julian(midnight),julian(tomorrow)
        if end <= start or midnight.astimezone(timezone.utc).astimezone(zone).date() != day:
            raise ValueError('This civil date does not exist in the selected time zone.')
        # Verify planetary data before rise_trans, which does not return ephemeris flags.
        position(start,swe.SUN); position(start,swe.MOON)
        def event(body, mode, since=start, until=end):
            status, times = swe.rise_trans(since,body,mode,(longitude,latitude,0),1013.25,15,swe.FLG_SWIEPH)
            return times[0] if status == 0 and since <= times[0] < until else None
        # Standard convention (as the US Naval Observatory): the upper limb on the horizon with
        # refraction, seen from the place, within the civil day.
        events = dict(sunrise=event(swe.SUN,swe.CALC_RISE),sunset=event(swe.SUN,swe.CALC_SET),
                      moonrise=event(swe.MOON,swe.CALC_RISE),moonset=event(swe.MOON,swe.CALC_SET))
        # Drik Panchang's published moon times match a different convention: the Moon's centre on the
        # true horizon, without refraction, within the Panjika day from sunrise to the next sunrise.
        panjika_moon = None
        if events['sunrise'] is not None:
            next_sunrise = event(swe.SUN,swe.CALC_RISE,events['sunrise']+1/1440,events['sunrise']+2)
            if next_sunrise is not None:
                centre = swe.BIT_DISC_CENTER|swe.BIT_NO_REFRACTION
                window = dict(since=events['sunrise'],until=next_sunrise)
                panjika_moon = dict(moonrise=event(swe.MOON,swe.CALC_RISE|centre,**window),
                                    moonset=event(swe.MOON,swe.CALC_SET|centre,**window),
                                    day_start=events['sunrise'],day_end=next_sunrise)
        reference = events['sunrise'] if events['sunrise'] is not None else julian(datetime.combine(day,time(12),zone))
        limbs = {kind:intervals(start,end,kind,zone) for kind in WIDTHS}
        snapshot = {kind:name_for(kind,math.floor(phase(reference,kind)/width)) for kind,width in WIDTHS.items()}
        warnings = ['Astronomical Drik calculation only. Bengali calendar conversion, festival dates and ritual timings are not yet implemented.',
                    'Rise/set assumes a level sea horizon, 1013.25 hPa and 15°C; terrain and actual weather can change observed times.',
                    '1900–2100 is the computation range, not a claim of full historical or traditional validation.']
        if events['sunrise'] is None: warnings.append('No sunrise on this civil date; limb summary uses local noon.')
        if day.year < 1970: warnings.append('Pre-1970 time-zone history may be incomplete; confirm the historical civil time convention.')
        return dict(date=day.isoformat(),location=dict(latitude=latitude,longitude=longitude,timezone=timezone_name),
            day_start=midnight.isoformat(),day_end=tomorrow.isoformat(),day_hours=(tomorrow.astimezone(timezone.utc)-midnight.astimezone(timezone.utc)).total_seconds()/3600,
            reference=dict(kind='sunrise' if events['sunrise'] is not None else 'local noon',at=instant(reference).astimezone(zone).isoformat()),
            events={key:instant(value).astimezone(zone).isoformat() if value is not None else None for key,value in events.items()},
            event_convention='Upper limb on the horizon with standard refraction (1013.25 hPa, 15°C), seen from the place; civil day from midnight. Agrees with the US Naval Observatory within 34 seconds outside the Arctic in 120 checked cases.',
            panjika_moon=None if panjika_moon is None else dict(
                {key:instant(value).astimezone(zone).isoformat() if value is not None else None for key,value in panjika_moon.items()},
                convention="Moon's centre on the true horizon, without refraction, seen from the place; Panjika day from sunrise to the next sunrise. Matches Drik Panchang's published times in six checked cases; not yet checked against a printed Bengali Panjika."),
            snapshot=snapshot,limbs=limbs,moon_pada=math.floor(phase(reference,'nakshatra')/(360/108))%4+1,
            provenance=dict(method='Drik · Lahiri ayanamsa',engine='Swiss Ephemeris',engine_version=swe.version,
                wrapper_version=swe.__version__,tzdata_version=tzdata.__version__,rules_version='stella-drik-0.1.0',
                coordinates='Apparent geocentric longitudes; sidereal for Nakshatra/Yoga',ephemeris=manifest,
                sources=[dict(title='IMD Positional Astronomy Centre — Panchanga definitions',url='https://packolkata.imd.gov.in/panchang/en/explanation'),
                         dict(title='Swiss Ephemeris programmer documentation',url='https://www.astro.com/swisseph/swephprg.htm')]),warnings=warnings)
