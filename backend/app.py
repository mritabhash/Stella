from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import secrets
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from .engine import calculate

RUNTIME = Path(__file__).resolve().parent.parent / '.runtime'
RUNTIME.mkdir(exist_ok=True)
TOKEN_PATH = RUNTIME / 'stella-api-token'
if not TOKEN_PATH.exists(): TOKEN_PATH.write_text(secrets.token_urlsafe(32))
TOKEN = TOKEN_PATH.read_text().strip()
app = FastAPI(title='Stella Panjika',docs_url=None,redoc_url=None,openapi_url=None)

class DayRequest(BaseModel):
    model_config = ConfigDict(extra='forbid',allow_inf_nan=False)
    date: date
    latitude: float = Field(ge=-90,le=90)
    longitude: float = Field(ge=-180,le=180)
    timezone: str = Field(max_length=100)
    method: str = 'drik-lahiri'

    @field_validator('date')
    @classmethod
    def date_range(cls,value):
        if not 1900 <= value.year <= 2100: raise ValueError('Supported computation range is 1900–2100.')
        return value

    @field_validator('timezone')
    @classmethod
    def valid_zone(cls,value):
        try: ZoneInfo(value)
        except (ZoneInfoNotFoundError,ValueError): raise ValueError('Use a valid IANA time zone.')
        return value

    @field_validator('method')
    @classmethod
    def valid_method(cls,value):
        if value != 'drik-lahiri': raise ValueError('Only Drik with Lahiri ayanamsa is implemented.')
        return value

@app.get('/health')
def health(): return {'status':'ok','service':'stella-panjika'}

@app.post('/api/characters/{character}/panjika/day')
def day(character: str, request: DayRequest, x_stella_token: str = Header(default='')):
    if character != 'stella': raise HTTPException(403,'Panjika is available only to Stella.')
    if not secrets.compare_digest(x_stella_token,TOKEN): raise HTTPException(401,'Local service credential required.')
    try: return calculate(request.date,request.latitude,request.longitude,request.timezone)
    except ValueError as error: raise HTTPException(422,str(error)) from error
    except (RuntimeError,FileNotFoundError) as error:
        raise HTTPException(503,'Calculation data unavailable. Check the backend ephemeris files.') from error

from datetime import time
from .natal import birth_chart
import swisseph as swe

class BirthRequest(DayRequest):
    time: time
    fold: int | None = Field(default=None,ge=0,le=1)
    latitude: float = Field(gt=-89,lt=89)

@app.post('/api/characters/{character}/charts/natal')
def natal(character: str, request: BirthRequest, x_stella_token: str = Header(default='')):
    if character != 'stella': raise HTTPException(403,'Birth charts are available only to Stella.')
    if not secrets.compare_digest(x_stella_token,TOKEN): raise HTTPException(401,'Local service credential required.')
    try: return birth_chart(request.date,request.time,request.latitude,request.longitude,request.timezone,request.fold)
    except ValueError as error: raise HTTPException(422,str(error)) from error
    except (RuntimeError,FileNotFoundError,swe.Error) as error: raise HTTPException(503,'Unable to calculate this chart with the configured ephemeris.') from error
