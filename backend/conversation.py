"""Loopback-only Stella conversation adapter."""
import json
import re
import secrets
import base64
import io
import asyncio
from pathlib import Path
from PIL import Image, ImageOps
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .app import TOKEN, DayRequest, day
from .chart_chat import birth_reply
from .consultation import BirthProfile, ConsultationState, consult
from .chat_quality import repetition_start, system_instruction
from .panjika_glossary import glossary_reply

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
PLACES = {
    "Kolkata": ("kolkata|কলকাতা", 22.5726, 88.3639, "Asia/Kolkata"),
    "Dhaka": ("dhaka|ঢাকা", 23.8103, 90.4125, "Asia/Dhaka"),
    "Sydney": ("sydney|সিডনি", -33.8688, 151.2093, "Australia/Sydney"),
    "London": ("london|লন্ডন", 51.5074, -.1278, "Europe/London"),
}
DAILY = re.compile("panjika|ponjika|tithi|nakshatra|পঞ্জিকা|পঞ্জীকা|তিথি|নক্ষত্র", re.I)


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2400)


class Chat(BaseModel):
    profile: BirthProfile | None = None
    consultation: ConsultationState | None = None
    image: str | None = Field(default=None,max_length=2800000)
    messages: list[Turn] = Field(min_length=1, max_length=8)
    language: Literal["en", "bn-IN", "bn-BD"] = "en"


def daily_reply(message, language, events=None):
    bn = language != "en" or bool(re.search("[অ-হ]", message))
    places = [p for p in PLACES if re.search(PLACES[p][0], message, re.I)]
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", message)
    today = re.search(r"\btoday\b|আজ", message, re.I)
    if len(places) != 1 or len(dates) + bool(today) != 1:
        return ("কোন দিনের, কোন শহরের পঞ্জিকা দেখতে চান? তারিখটি YYYY-MM-DD আকারে দিন। শহর হিসেবে কলকাতা, ঢাকা, লন্ডন বা সিডনি বেছে নিতে পারেন।" if bn else
                "Which date and city should I look up? Use YYYY-MM-DD or today, with Kolkata, Dhaka, London or Sydney.")
    city = places[0]
    _, lat, lon, zone = PLACES[city]
    try:
        when = date.fromisoformat(dates[0]) if dates else datetime.now(ZoneInfo(zone)).date()
        request = DayRequest(date=when, latitude=lat, longitude=lon, timezone=zone)
    except ValueError:
        return "১৯০০–২১০০ সালের একটি বৈধ তারিখ দিন।" if bn else "Please use a valid date between 1900 and 2100."
    report = day("stella", request, TOKEN)
    if events is not None:
        events["X-Stella-Activity"] = "panjika.result.ready"
    labels = ["তিথি", "নক্ষত্র", "যোগ", "করণ"] if bn else ["Tithi", "Nakshatra", "Yoga", "Karana"]
    rows = [f"- {label} · {report['snapshot'][key]}" for label, key in zip(labels, ("tithi", "nakshatra", "yoga", "karana"))]
    return "\n\n".join([f"**{city} · {when}**", f"{report['reference']['kind']} · {report['reference']['at']} ({zone})", "\n".join(rows), report["provenance"]["method"] + " · Swiss Ephemeris"])


@app.post("/api/characters/{character}/chat")
async def chat(character: str, body: Chat, x_stella_token: str = Header(default="")):
    if not secrets.compare_digest(x_stella_token, TOKEN):
        raise HTTPException(401)
    if character != "stella":
        raise HTTPException(403)
    if body.messages[-1].role != "user":
        raise HTTPException(422)
    question = body.messages[-1].content
    if body.profile is not None and not body.image:
        resolved = consult(question, body.profile, body.consultation, body.language, x_stella_token, PLACES)
        if resolved is not None:
            answer, continuation = resolved
            headers = {"Cache-Control": "no-store"}
            if continuation is not None:
                encoded = continuation.model_dump_json().encode("utf-8")
                headers["X-Stella-Consultation"] = base64.urlsafe_b64encode(encoded).decode("ascii")
            return StreamingResponse(iter([answer]), media_type="text/plain", headers=headers)
    image = None
    if body.image:
        try:
            prefix, data = body.image.split(",",1)
            if prefix not in {"data:image/png;base64","data:image/jpeg;base64","data:image/webp;base64"}:
                raise ValueError()
            raw = base64.b64decode(data,validate=True)
            if len(raw)>2097152:
                raise ValueError()
            with Image.open(io.BytesIO(raw),formats=["PNG","JPEG","WEBP"]) as pic:
                if pic.width*pic.height>12000000 or min(pic.size)<16:
                    raise ValueError()
                pic.thumbnail((1024,1024))
                buf=io.BytesIO()
                ImageOps.exif_transpose(pic).convert("RGB").save(buf,format="JPEG",quality=85)
                image="data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
        except (ValueError,OSError,Image.DecompressionBombError):
            raise HTTPException(422,"Invalid or oversized image")
    events = {}
    definition = glossary_reply(question, body.language) if not image else None
    if definition:
        return StreamingResponse(iter([definition]), media_type="text/plain")
    result = birth_reply(body.messages, body.language, PLACES, x_stella_token, events) if not image else None
    if result is not None:
        return StreamingResponse(iter([result]), media_type="text/plain",headers=events)
    if not image and DAILY.search(question):
        return StreamingResponse(iter([daily_reply(question, body.language,events)]), media_type="text/plain",headers=events)
    instruction = system_instruction(body.language,question)
    history = [m.model_dump() for m in body.messages if m.role=="user" or repetition_start(m.content) is None]
    client = httpx.AsyncClient(timeout=60, trust_env=False)
    payload = {"messages": [{"role": "system", "content": instruction}] + history,
               "stream": True, "max_tokens": 320, "temperature": 0.7,"repeat_penalty":1.1}
    try:
        if image:
            payload["messages"][-1]["content"]=[{"type":"text","text":question},{"type":"image_url","image_url":{"url":image}}]
            payload["messages"][0]["content"]+=" Describe visible features with uncertainty. Do not infer health, lifespan or future events from photographs."
        req = client.build_request("POST", "http://127.0.0.1:8099/v1/chat/completions", json=payload,
                                   headers={"Authorization": "Bearer " + TOKEN})
        upstream = await client.send(req, stream=True)
        upstream.raise_for_status()
    except httpx.HTTPError:
        await client.aclose()
        raise HTTPException(503, "Stella’s local model is unavailable.")

    async def tokens():
        text = ""
        sent = 0
        try:
            async for line in upstream.aiter_lines():
                if line.startswith("data: ") and line[6:] != "[DONE]":
                    delta = json.loads(line[6:])["choices"][0]["delta"].get("content") or ""
                    if not delta:
                        continue
                    text += delta
                    if any(c.isspace() or c in ".,!?।" for c in delta) and repetition_start(text) is not None:
                        yield ("\n\nMy reply got stuck. Please regenerate it." if body.language=="en"
                               else "\n\nউত্তরটি আটকে গেছে। আবার চেষ্টা করুন।")
                        return
                    if len(text)-sent>=120:
                        yield text[sent:]
                        sent=len(text)
            if text[sent:]:
                yield text[sent:]
        finally:
            await upstream.aclose()
            await client.aclose()
    return StreamingResponse(tokens(), media_type="text/plain")


speech_lock = asyncio.Lock()

@app.post("/api/characters/stella/transcribe")
async def transcribe(request: Request, x_stella_token: str = Header(default="")):
    if not secrets.compare_digest(x_stella_token,TOKEN):
        raise HTTPException(401)
    audio=bytearray()
    async for chunk in request.stream():
        if len(audio)+len(chunk)>8388608:
            raise HTTPException(413)
        audio.extend(chunk)
    if not audio:
        raise HTTPException(422)
    if speech_lock.locked():
        raise HTTPException(429)
    async with speech_lock:
        root=Path(__file__).resolve().parents[1]
        proc=await asyncio.create_subprocess_exec(str(root/".ai-venv/Scripts/python.exe"),str(root/"scripts/transcribe_clip.py"),
            stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
        try:
            output,_=await asyncio.wait_for(proc.communicate(audio),120)
            if proc.returncode:
                raise HTTPException(422,"Could not transcribe clip")
            return json.loads(output)
        except TimeoutError:
            raise HTTPException(504)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()
