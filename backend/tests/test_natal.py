from datetime import date,time
import pytest
from backend.natal import birth_chart

def test_natal_geometry():
    c=birth_chart(date(1999,12,2),time(14,30),22.5726,88.3639,'Asia/Kolkata')
    assert c['utc_time'].endswith('09:00:00+00:00')
    assert len(c['planets'])==9 and len(c['houses'])==12
    assert abs((c['planets'][-1]['longitude']-c['planets'][-2]['longitude'])%360-180)<1e-9
    assert all(1<=p['house']<=12 and 1<=p['pada']<=4 for p in c['planets'])
    assert c['ascendant']['house']==1

def test_dst_nonexistent():
    with pytest.raises(ValueError,match='did not exist'):
        birth_chart(date(2026,3,29),time(1,30),51.5,0,'Europe/London')

def test_dst_ambiguous():
    args=(date(2026,10,25),time(1,30),51.5,0,'Europe/London')
    with pytest.raises(ValueError,match='twice'): birth_chart(*args)
    assert birth_chart(*args,0)['utc_time']!=birth_chart(*args,1)['utc_time']
