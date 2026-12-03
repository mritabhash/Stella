from datetime import datetime,timezone,timedelta
import pytest
from backend.dasha import vimshottari,YEAR_DAYS
BIRTH=datetime(2000,1,1,tzinfo=timezone.utc)
def test_boundary_and_sequence():
    d=vimshottari(BIRTH,0)
    assert d['birth_lord']=='Ketu' and d['balance_years']==7
    assert d['periods'][0]['start']==BIRTH.isoformat()
    assert (datetime.fromisoformat(d['periods'][-1]['end'])-BIRTH).total_seconds()/86400==120*YEAR_DAYS

def test_half_nakshatra_and_existing_subperiod():
    d=vimshottari(BIRTH,20)
    assert d['birth_lord']=='Venus'
    assert d['balance_years']==pytest.approx(10)
    first=d['periods'][0]
    assert datetime.fromisoformat(first['start'])==BIRTH-timedelta(days=10*YEAR_DAYS)
    assert first['subperiods'][0]['lord']=='Rahu'
    assert first['subperiods'][0]['visible_start']==BIRTH.isoformat()

def test_contiguous_subperiods():
    for p in vimshottari(BIRTH,245.7)['periods']:
        assert p['subperiods'][-1]['end']==p['end']
        for a,b in zip(p['subperiods'],p['subperiods'][1:]): assert a['end']==b['start']

def test_wrap():
    assert vimshottari(BIRTH,360)==vimshottari(BIRTH,0)
