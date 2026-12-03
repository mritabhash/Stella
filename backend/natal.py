from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from .dasha import vimshottari
import swisseph as swe
from .engine import LOCK, EPHE, verified_manifest, julian, NAKSHATRA

SIGNS=['Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces']
def birth_chart(day,clock,latitude,longitude,zone_name,fold=None):
    naive=datetime.combine(day,clock)
    if naive.tzinfo is not None: raise ValueError('Birth time must be local, without an offset.')
    zone=ZoneInfo(zone_name)
    candidates=[]
    for f in (0,1):
        local=naive.replace(tzinfo=zone,fold=f)
        if local.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)==naive:
            candidates.append(local)
    if not candidates: raise ValueError('This local time did not exist because the clock moved forward.')
    if len({x.utcoffset() for x in candidates})>1 and fold is None:
        raise ValueError('This local time occurred twice. Select first or second occurrence.')
    local=naive.replace(tzinfo=zone,fold=fold or 0)
    with LOCK:
        manifest=verified_manifest()
        swe.set_ephe_path(str(EPHE.resolve()));swe.set_sid_mode(swe.SIDM_LAHIRI)
        jd=julian(local)
        cusps,angles=swe.houses_ex(jd,latitude,longitude,b'W',swe.FLG_SIDEREAL)
        asc=angles[0]%360
        def describe(value):
            value%=360
            return dict(longitude=value,sign=SIGNS[int(value//30)],degree=value%30,
                house=(int(value//30)-int(asc//30))%12+1,
                nakshatra=NAKSHATRA[int(value/(360/27))],pada=int(value/(360/108))%4+1)
        planets=[]
        for name,body in [('Sun',swe.SUN),('Moon',swe.MOON),('Mercury',swe.MERCURY),('Venus',swe.VENUS),('Mars',swe.MARS),('Jupiter',swe.JUPITER),('Saturn',swe.SATURN),('Rahu',swe.MEAN_NODE)]:
            values,flags=swe.calc_ut(jd,body,swe.FLG_SWIEPH|swe.FLG_SIDEREAL|swe.FLG_SPEED)
            if body!=swe.MEAN_NODE and not flags&swe.FLG_SWIEPH: raise RuntimeError('Ephemeris fallback refused.')
            planets.append(dict(name=name,**describe(values[0]),speed=values[3],retrograde=values[3]<0))
        rahu=planets[-1]
        planets.append(dict(name='Ketu',**describe(rahu['longitude']+180),speed=rahu['speed'],retrograde=rahu['retrograde']))
        return dict(dasha=vimshottari(local,planets[1]['longitude']),local_time=local.isoformat(),utc_time=local.astimezone(timezone.utc).isoformat(),
            location=dict(latitude=latitude,longitude=longitude,timezone=zone_name),ascendant=describe(asc),
            midheaven=describe(angles[1]),planets=planets,houses=[dict(number=i+1,**describe(c)) for i,c in enumerate(cusps)],
            method='Sidereal Lahiri · whole-sign houses · mean lunar nodes',engine_version=swe.version,ephemeris=manifest,
            note='Astronomical natal positions only; Vimshottari periods included; no predictions or compatibility interpretation.',
            historical_warning='Pre-1970 civil time conventions should be independently confirmed.' if day.year<1970 else None)
