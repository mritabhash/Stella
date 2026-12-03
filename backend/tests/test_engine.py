from datetime import date, datetime
from zoneinfo import ZoneInfo
import pytest
from fastapi.testclient import TestClient
from backend.app import app, TOKEN
from backend.engine import calculate, name_for

def daily(day,lat=22.5726,lon=88.3639,zone='Asia/Kolkata'):
    return calculate(date.fromisoformat(day),lat,lon,zone)

@pytest.fixture(scope='module')
def december(): return daily('2026-12-02')

def test_published_imd_limb_transitions(december):
    # Independent reference: IMD PAC Rashtriya Panchang 1948, Agrahayana day 11.
    # https://packolkata.imd.gov.in/panchang/en/agrahayana (retrieved 2026-12-02)
    # Published in IST, rounded to minutes. Allow 60 seconds; not an accuracy claim
    # for other dates or a validation of traditional Bengali calendar rules.
    expected={'tithi':('Krishna Navami','22:53'), 'nakshatra':('Purva Phalguni','08:55'),
              'yoga':('Vishkambha','10:32'),'karana':('Taitila','10:59')}
    for kind,(name,clock) in expected.items():
        interval=december['limbs'][kind][0]
        assert interval['name']==name
        published=datetime.fromisoformat('2026-12-02T'+clock+':00+05:30')
        assert abs((datetime.fromisoformat(interval['end'])-published).total_seconds()) < 60

@pytest.mark.parametrize('day',['1900-01-01','2000-02-29','2026-12-09','2100-12-31'])
def test_full_contiguous_coverage(day):
    result=daily(day)
    for intervals in result['limbs'].values():
        assert intervals[0]['fraction_start']==0
        assert intervals[-1]['fraction_end']==1
        for a,b in zip(intervals,intervals[1:]):
            assert a['end']==b['start']
            assert a['fraction_end']==b['fraction_start']
        for row in intervals:
            assert datetime.fromisoformat(row['start']) < datetime.fromisoformat(row['end'])

@pytest.mark.parametrize('day,hours',[('2026-03-29',23),('2026-10-25',25)])
def test_dst_civil_day(day,hours):
    result=daily(day,51.5074,-.1278,'Europe/London')
    assert result['day_hours']==hours
    assert result['limbs']['tithi'][-1]['fraction_end']==1

def test_polar_sunrise_missing():
    result=daily('2026-06-21',69.6492,18.9553,'Europe/Oslo')
    assert result['events']['sunrise'] is None
    assert result['events']['sunset'] is None
    assert result['reference']['kind']=='local noon'

def test_skipped_civil_date():
    with pytest.raises(ValueError): daily('2011-12-30',-13.85,-171.75,'Pacific/Apia')

def test_fixed_karanas_and_new_moon():
    assert [name_for('karana',i) for i in (0,1,56,57,58,59)]==['Kimstughna','Bava','Vishti','Shakuni','Chatushpada','Naga']
    names=[x['name'] for d in ('2026-12-08','2026-12-09','2026-12-10') for x in daily(d)['limbs']['tithi']]
    assert 'Amavasya' in names and 'Shukla Pratipada' in names

def test_location_changes_rise_not_geocentric_transitions(december):
    other=daily('2026-12-02',23.183333,82.5)
    assert other['events']['sunrise'] != december['events']['sunrise']
    assert other['limbs']==december['limbs']

client=TestClient(app)
payload={'date':'2026-12-02','latitude':22.5726,'longitude':88.3639,'timezone':'Asia/Kolkata'}
url='/api/characters/stella/panjika/day'
def test_character_permission():
    assert client.post(url,json=payload).status_code==401
    assert client.post('/api/characters/rhea/panjika/day',json=payload,headers={'x-stella-token':TOKEN}).status_code==403
    assert client.post(url,json=payload,headers={'x-stella-token':TOKEN}).status_code==200

@pytest.mark.parametrize('change',[{'date':'1899-12-31'},{'date':'2101-01-01'},{'latitude':91},{'longitude':181},{'timezone':'No/Such_Zone'},{'method':'surya-siddhanta'},{'extra':'unexpected'}])
def test_reject_invalid_inputs(change):
    assert client.post(url,json={**payload,**change},headers={'x-stella-token':TOKEN}).status_code==422
