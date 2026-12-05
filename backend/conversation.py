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
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import accounts, speech, store
from .body_limit import BodyLimit
from .app import TOKEN, DayRequest, day
from .chart_chat import birth_reply, place_choices
from .dates import DATE_REASONS, normalise as read_dates, question as date_question
from .consultation import BirthProfile, ConsultationState, consult, matching_place
from .places import clean, familiar_cities, is_country, stands_alone
from .chat_quality import REPLY_TOKENS, fit_history, repetition_start, system_instruction
from .answer_verification import verified_chunks
from .panjika_glossary import glossary_reply
from .planner import resolve_plan, explicit_plan, named_subject, requested_relation

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(accounts.router)
app.add_middleware(BodyLimit)


@app.exception_handler(RequestValidationError)
async def invalid_request(_, error):
    # FastAPI's default response echoes submitted values, which can include passwords and birth details.
    return JSONResponse({"detail": [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]}, 422)


@app.exception_handler(store.ErasureRecordError)
async def accounts_closed(_, error):
    # The accounts stay closed until an operator puts back the erasure record or restores.
    accounts.log.error("Accounts are closed: %s", error)
    return JSONResponse({"detail": "Accounts are unavailable. Please try again later."}, 503)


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
    comparison_profile: BirthProfile | None = None
    consultation: ConsultationState | None = None
    image: str | None = Field(default=None,max_length=2800000)
    messages: list[Turn] = Field(min_length=1, max_length=8)
    language: Literal["en", "bn-IN", "bn-BD"] = "en"
    # References to the signed-in user's own records. These require a bearer session.
    profile_id: str | None = Field(default=None, min_length=1, max_length=100)
    comparison_profile_id: str | None = Field(default=None, min_length=1, max_length=100)
    conversation_id: str | None = Field(default=None, min_length=1, max_length=100)


# A capitalised phrase after in, for or at, up to the next clause.
NAMED_PLACE = re.compile(r"\b(?i:in|for|at)\s+(?=([^\W\d_a-z][^\d?!।;:]*))")
CLAUSE = re.compile(r",?\s+(?:on|for|in|at|and|or|today|tomorrow|now|tonight|please|what|which|when|is|how|from)\b.*", re.I | re.S)
LANGUAGE = re.compile(r"(?:english|bengali|bangla|hindi|sanskrit)\b", re.I)


def panjika_places(message):
    """Every city a message names, as lists of candidates. An unknown or doubtful city has none.

    The caller calculates only for one city with one candidate. Population never breaks a tie.
    """
    message = clean(message)
    found, spans = [], []
    for match in NAMED_PLACE.finditer(message):
        phrase = CLAUSE.sub("", match[1]).strip(" ,.'’\"")
        if not phrase or LANGUAGE.match(phrase) or is_country(phrase):
            continue
        preset = matching_place(phrase, PLACES)
        options = [preset] if preset else [
            (", ".join(dict.fromkeys(filter(None, (p["name"], p["region"], p["country"])))), p["lat"], p["lon"], p["zone"])
            for p in place_choices(phrase)]
        if options or "," in phrase:
            start = message.index(phrase, match.start(1))
            spans.append((start, start + len(phrase)))
            found.append(options if stands_alone(message, *spans[-1]) else [])
    for start, end, city in familiar_cities(message, PLACES):
        if not any(a <= start < b for a, b in spans):
            found.append([(city, *PLACES[city][1:])] if city else [])
    return [options for i, options in enumerate(found) if options not in found[:i]]


def daily_reply(message, language, events=None):
    bn = language != "en" or bool(re.search("[অ-হ]", message))
    places = panjika_places(message)
    if len(places) == 1 and len(places[0]) > 1:
        names = "\n".join(f"- {option[0]}" for option in places[0][:5])
        return (("কোন জায়গাটি বোঝাতে চেয়েছেন? অঞ্চল বা দেশের নাম-সহ প্রশ্নটি আবার লিখুন।" if bn else
                 "Which place do you mean? Please ask again with its region or country.") + "\n\n" + names)
    # Dates may be written in Bengali or English, with Bengali or ASCII numerals.
    normal, unsettled = read_dates(message)
    unsettled = [item for item in unsettled if item.reason in DATE_REASONS]
    if unsettled:
        return date_question(unsettled, bn)
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", normal)
    today = re.search(r"\btoday\b|আজ", message, re.I)
    if len(places) != 1 or not places[0] or len(dates) + bool(today) != 1:
        return ("কোন দিনের, কোন শহরের পঞ্জিকা দেখতে চান? তারিখটি YYYY-MM-DD আকারে দিন। শহর হিসেবে কলকাতা, ঢাকা, লন্ডন বা সিডনি বেছে নিতে পারেন। অন্য শহরের নাম ইংরেজিতে লিখুন, যেমন in Tokyo, Japan।" if bn else
                "Which date and city should I look up? Use YYYY-MM-DD or today, and a city such as Kolkata or “in Tokyo, Japan”.")
    city, lat, lon, zone = places[0][0]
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
async def chat(character: str, body: Chat, x_stella_token: str = Header(default=""), authorization: str = Header(default="")):
    """Resolve the signed-in user's records, answer, and save the turn when asked to."""
    if not secrets.compare_digest(x_stella_token, TOKEN):
        raise HTTPException(401)
    if character != "stella":
        raise HTTPException(403)
    if not (accounts.REQUIRE_LOGIN or authorization or body.profile_id or body.comparison_profile_id or body.conversation_id):
        return await answer(character, body, x_stella_token)
    user = accounts.authenticate(authorization)
    if body.profile and body.profile_id or body.comparison_profile and body.comparison_profile_id:
        raise HTTPException(422, "Send a profile or its saved id, not both.")
    if body.conversation_id:
        accounts.require_writable(user, character, body.conversation_id)
    saved = {field: accounts.saved_profile(user["id"], profile_id) for field, profile_id in
             (("profile", body.profile_id), ("comparison_profile", body.comparison_profile_id)) if profile_id}
    accounts.limit_chat(user["id"])
    response = await answer(character, body.model_copy(update=saved), x_stella_token)
    if body.conversation_id:
        state = response.headers.get("X-Stella-Consultation")
        response.body_iterator = accounts.recorded(
            response.body_iterator, user, body.conversation_id, body.messages[-1].content,
            base64.urlsafe_b64decode(state).decode() if state else None)
    return response


def definition_response(question, language, character):
    """A sourced explanation, or None. A named city makes the question a calculation."""
    definition = glossary_reply(question, language, character)
    if not definition or panjika_places(question):
        return None
    text, passages = definition
    # Record ids stay out of the chat text; resolve_citation maps them back to the records.
    headers = {"X-Stella-Passages": ",".join(p.id for p in passages)} if passages else {}
    return StreamingResponse(iter([text]), media_type="text/plain", headers=headers)


async def answer(character, body, x_stella_token):
    """Route one authorised request to the engines, the glossary or the language model."""
    if body.messages[-1].role != "user":
        raise HTTPException(422)
    question = body.messages[-1].content
    previous_subject=next((p for p in (body.profile,body.comparison_profile)
                           if p and body.consultation and body.consultation.profile_id==p.id
                           and body.consultation.profile_revision==p.revision()),None)
    matching_context=previous_subject is not None
    plan=None if body.image else explicit_plan(question, matching_context)
    # Preserve direct-input clarifications: the existing parser checks its previous
    # question before using a bare date, clock or city as the missing field.
    manual_events={}
    manual=None
    if not body.image and not plan:
        manual=birth_reply(body.messages,body.language,PLACES,x_stella_token,manual_events)
        if manual is not None:
            return StreamingResponse(iter([manual]),media_type="text/plain",headers=manual_events)
        # A glossary term needs no model call to classify it.
        definition = definition_response(question, body.language, character)
        if definition:
            return definition
        plan=await resolve_plan(question,matching_context,x_stella_token)
    bn=body.language!="en" or bool(re.search("[অ-হ]",question))
    unavailable=[t for t in (plan.tasks if plan else []) if t in ("muhurta","compatibility","festival","prediction")]
    partial=""
    if unavailable:
        names={"muhurta":"Muhurta rules","compatibility":"compatibility","festival":"festival dates","prediction":"personal predictions"}
        partial=("এই অনুরোধের জন্য যাচাই করা নিয়ম এখনও যুক্ত হয়নি।" if bn else
                 "This part requires additional verified coverage: "+", ".join(names[t] for t in unavailable)+".")
    subject=previous_subject if plan and matching_context and plan.action!="new" and plan.person=="unspecified" and not re.search(r"\bmy\b|আমার|\bamar\b",question,re.I) else body.profile
    relation=requested_relation(question) if plan else None
    if plan and relation and any(t in plan.tasks for t in ("chart","dasha","compatibility","muhurta")):
        relatives=[p for p in (body.profile,body.comparison_profile) if p and p.relationship==relation]
        if len(relatives)!=1 or (plan.person=="multiple" and relatives[0]!=body.comparison_profile):
            return StreamingResponse(iter(["এই সম্পর্কে কার প্রোফাইল ব্যবহার করব?" if bn else
                f"Which profile belongs to your {relation}? Share a profile labelled with that relationship."]),media_type="text/plain")
        if plan.person!="multiple":
            subject=relatives[0]
            plan=plan.model_copy(update={"person":"selected"})
    if plan and not body.image and plan.person!="multiple" and any(t in plan.tasks for t in ("chart","dasha")):
        requested=named_subject(question)
        if requested:
            matches=[p for p in (body.profile,body.comparison_profile) if p and p.name.casefold()==requested]
            if len(matches)!=1:
                return StreamingResponse(iter(["কার জন্মপ্রোফাইল ব্যবহার করব?" if bn else
                    "Which person should I use? Select their saved profile in this chat."]),media_type="text/plain")
            subject=matches[0]
            plan=plan.model_copy(update={"person":"selected"})
    if (plan and plan.person=="multiple" and body.profile and body.comparison_profile
            and body.profile.id!=body.comparison_profile.id
            and any(t in plan.tasks for t in ("chart","dasha","compatibility","muhurta"))):
        requests = [t for t in plan.tasks if t in ("chart","dasha")] or ["chart"]
        personal_plan = plan.model_copy(update={"tasks":requests,"person":"selected","action":"new"})
        answers = []
        for person in (body.profile,body.comparison_profile):
            result = consult("",person,body.consultation if person is body.profile else None,
                             body.language,x_stella_token,PLACES,plan=personal_plan)
            answer = result[0]
            if not answer.startswith("**"):
                answer = f"**{person.name}**\n\n{answer}"
            answers.append(answer)
        if "panjika" in plan.tasks:
            answers.append(daily_reply(question,body.language))
        if partial:
            answers.append(partial)
        return StreamingResponse(iter(["\n\n".join(answers)]),media_type="text/plain",headers={"Cache-Control":"no-store"})
    if plan and (plan.person in ("multiple","other") and plan.tasks!=["ordinary"] or plan.action=="clarify"):
        clarification=("কার প্রোফাইল ও কোন হিসাব দেখতে চান?" if bn else
                       "Which person and calculation should I use? Share the intended birth profile or provide the details.")
        return StreamingResponse(iter([clarification+(" "+partial if partial else "")]),media_type="text/plain")
    if subject is not None and plan:
        resolved = consult(question, subject, body.consultation, body.language, x_stella_token, PLACES,plan=plan)
        if resolved is not None:
            answer, continuation = resolved
            headers = {"Cache-Control": "no-store"}
            if continuation is not None:
                encoded = continuation.model_dump_json().encode("utf-8")
                headers["X-Stella-Consultation"] = base64.urlsafe_b64encode(encoded).decode("ascii")
            if "panjika" in plan.tasks:
                answer+="\n\n"+daily_reply(question,body.language)
            if partial:
                answer+="\n\n"+partial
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
    # Definitions yield to any other requested task and to a named city's calendar.
    other_task = plan and set(plan.tasks) - {"panjika", "ordinary"}
    definition = definition_response(question, body.language, character) if not image and not other_task else None
    if definition:
        return definition
    result = birth_reply(body.messages, body.language, PLACES, x_stella_token, events) if not image else None
    if result is not None:
        return StreamingResponse(iter([result+("\n\n"+partial if partial else "")]), media_type="text/plain",headers=events)
    if plan and "panjika" in plan.tasks:
        return StreamingResponse(iter([daily_reply(question, body.language,events)+("\n\n"+partial if partial else "")]), media_type="text/plain",headers=events)
    if partial:
        return StreamingResponse(iter([partial]),media_type="text/plain")
    if plan and ("dasha" in plan.tasks or "chart" in plan.tasks):
        prompt=("জন্মতারিখ, নথিভুক্ত স্থানীয় জন্মসময় ও জন্মস্থান দিন, অথবা একটি জন্মপ্রোফাইল বেছে নিন।" if bn else
                "Please share a birth profile or give the birth date, recorded local time and birthplace.")
        return StreamingResponse(iter([prompt]),media_type="text/plain")
    instruction = system_instruction(body.language,question)
    history = [m.model_dump() for m in body.messages if m.role=="user" or repetition_start(m.content) is None]
    history = fit_history(history, instruction, bool(image))
    client = httpx.AsyncClient(timeout=60, trust_env=False)
    payload = {"messages": [{"role": "system", "content": instruction}] + history,
               "stream": True, "max_tokens": REPLY_TOKENS, "temperature": 0.7,"repeat_penalty":1.1}
    try:
        if image:
            payload["messages"][-1]["content"]=[{"type":"text","text":question},{"type":"image_url","image_url":{"url":image}}]
            payload["messages"][0]["content"]+=" Describe visible features with uncertainty. Do not infer health, lifespan or future events from photographs."
        req = client.build_request("POST", "http://127.0.0.1:8099/v1/chat/completions", json=payload,
                                   headers={"Authorization": "Bearer " + TOKEN})
        upstream = await client.send(req, stream=True)
        upstream.raise_for_status()
    except httpx.HTTPError as error:
        await client.aclose()
        if isinstance(error, httpx.HTTPStatusError) and error.response.status_code == 400:
            raise HTTPException(422, "This message is too long for Stella. Please send a shorter one.")
        raise HTTPException(503, "Stella’s local model is unavailable.")

    async def model_deltas():
        async for line in upstream.aiter_lines():
            if line.startswith("data: ") and line[6:] != "[DONE]":
                delta = json.loads(line[6:])["choices"][0]["delta"].get("content")
                if delta:
                    yield delta

    async def tokens():
        try:
            async for chunk in verified_chunks(model_deltas(),body.language,question):
                yield chunk
        finally:
            await upstream.aclose()
            await client.aclose()
    return StreamingResponse(tokens(), media_type="text/plain")


transcriber = speech.Transcriber()

@app.post("/api/characters/stella/transcribe")
async def transcribe(request: Request, x_stella_token: str = Header(default=""), authorization: str = Header(default="")):
    if not secrets.compare_digest(x_stella_token,TOKEN):
        raise HTTPException(401)
    if accounts.REQUIRE_LOGIN:
        accounts.authenticate(authorization)
    audio=bytearray()
    async for chunk in request.stream():
        if len(audio)+len(chunk)>8388608:
            raise HTTPException(413)
        audio.extend(chunk)
    if not audio:
        raise HTTPException(422)
    try:
        return await transcriber.transcribe(bytes(audio))
    except speech.Busy:
        raise HTTPException(429)
    except speech.Unreadable:
        raise HTTPException(422,"Could not transcribe clip")
    except TimeoutError:
        raise HTTPException(504)
    except speech.Failed:
        raise HTTPException(503,"Local transcription unavailable")


@app.get("/api/characters/stella/places")
def birthplace_search(q: str, x_stella_token: str = Header(default=""), authorization: str = Header(default="")):
    if not secrets.compare_digest(x_stella_token,TOKEN):
        raise HTTPException(401)
    if accounts.REQUIRE_LOGIN:
        accounts.authenticate(authorization)
    if not 2 <= len(q.strip()) <= 150:
        raise HTTPException(422, "Enter 2–150 characters.")
    from .places import ATTRIBUTION, search
    return {"places":search(q),"attribution":ATTRIBUTION}
