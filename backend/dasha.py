"""Longitude-fraction Vimshottari, fixed 365.25-day years; UTC arithmetic."""
from datetime import timedelta,timezone
import math
LORDS=('Ketu','Venus','Sun','Moon','Mars','Rahu','Jupiter','Saturn','Mercury')
YEARS=(7,20,6,10,7,18,16,19,17)
YEAR_DAYS=365.25

def vimshottari(birth,moon_longitude):
    if birth.tzinfo is None or not math.isfinite(moon_longitude):
        raise ValueError('An aware birth instant and finite Moon longitude are required.')
    birth=birth.astimezone(timezone.utc)
    division=(moon_longitude%360)/(360/27)
    nak=int(division);fraction=division-nak;first=nak%9
    start=birth-timedelta(days=fraction*YEARS[first]*YEAR_DAYS)
    periods=[]
    for offset in range(9):
        lord=(first+offset)%9
        end=start+timedelta(days=YEARS[lord]*YEAR_DAYS)
        subs=[];substart=start
        for step in range(9):
            sub=(lord+step)%9
            subend=end if step==8 else substart+timedelta(days=YEARS[lord]*YEARS[sub]/120*YEAR_DAYS)
            if subend>birth:
                subs.append(dict(lord=LORDS[sub],start=substart.isoformat(),end=subend.isoformat(),visible_start=max(birth,substart).isoformat()))
            substart=subend
        periods.append(dict(lord=LORDS[lord],years=YEARS[lord],start=start.isoformat(),end=end.isoformat(),visible_start=max(start,birth).isoformat(),subperiods=subs))
        start=end
    return dict(system='Vimshottari',year_days=YEAR_DAYS,convention='Sidereal Moon longitude fraction; fixed 365.25-day year; UTC interval arithmetic',birth_lord=LORDS[first],balance_years=(1-fraction)*YEARS[first],nakshatra_index=nak,periods=periods,
        note='First period began before birth unless the Moon was exactly on a Nakshatra boundary. Only subperiods overlapping or following birth are shown. Dates depend on the year-length and ayanamsa convention; no life-event predictions are inferred.',
        source='https://developers.astrologics.in/blog/how-vimshottari-dasha-is-calculated')
