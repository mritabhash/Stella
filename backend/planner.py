"""Classify a turn; only application code can turn this plan into a tool call."""
import re
from typing import Literal
import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from .dates import BENGALI_TIME

Task = Literal["chart","dasha","panjika","compatibility","muhurta","festival","prediction","ordinary"]
Action = Literal["new","next_year","boundary","correct_time","correct_other","clarify"]
Person = Literal["selected","other","multiple","unspecified"]


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    tasks: list[Task] = Field(min_length=1,max_length=8)
    action: Action = "new"
    person: Person = "unspecified"


terms = {
    "dasha":r"da(?:sh|s+|s+h)a|dahsa|dosha (?:period|chol)|দশা|planetary (?:period|cycle)|ruling (?:period|planet)|which planet (?:rules|governs)",
    "chart":r"birth\s*chart|\bcharts?\b|natal|kund[al]+i|jonmo\s*(?:chok|chhok)|জন্মছক|লগ্ন|ascendant|rising sign",
    "panjika":r"pa[nm]ji(?:ka|qa)|ponjika|panchang|পঞ্জিকা|পঞ্জীকা|(?<!অ)তিথি|tithi|nakshatra|নক্ষত্র|\bkarana\b|(?<![\u0980-\u09ff])করণ(?![\u0980-\u09ff]|\s*কারক)|"
              # Yoga alone is usually exercise, so require the wording of a calendar value.
              r"\b(?:today[’']?s|current) yoga(?=\s*(?:[?.!]|$)|\s+(?:now|in|for|at|on)\b)|"
              r"\bthe yoga(?=\s+(?:now|today|tonight|tomorrow|(?:on|for) \d)|\s+(?:in|for|at)\s+[^?]*(?:today|now|\d{4}))|"
              r"(?:আজকের|এখনকার|এখন)\s+যোগ(?![\u0980-\u09ff])",
    "compatibility":r"compatib|match (?:our|their) charts|কুণ্ডলী মিল|কুষ্ঠি মেল|কুষ্ঠি মিল|kundli mil",
    "muhurta":r"muhur?t|auspicious (?:day|date|time)|wedding date|wedding day|বিয়ের তারিখ|বিয়ের তারিখ|শুভক্ষণ|shubho (?:din|shomoy)",
    "festival":r"festival date|when (?:is|does).*?puja|পুজো কবে|পূজা কবে|pujo kobe",
    "prediction":r"biye kobe|বিয়ে কবে|বিয়ে কবে|when will i (?:marry|get married|die)|guarantee.*(?:profit|return)",
}
MULTI=r"\b(?:our|both|compare|compatibility|the two of us)\b|আমাদের|দুজন|amader"
OTHER=r"\b(?:hers?|him|his|theirs?|mother|father|partner|spouse|wife|husband|sister|brother)\b|(?<![\u0980-\u09ff])(?:ওর|ওরা|ওদের)(?![\u0980-\u09ff])|ওনার|তাঁর|মায়ের|মায়ের|বাবার|\b(?:amar ma(?:yer)?|or ta)\b"
NEXT=r"next (?:calendar )?year|year (?:ahead|after this)|আগামী বছর|পরের বছর|সামনের বছর|agami boch[h]?or|porer boch[h]?or|samner boch[h]?or"
BOUNDARY=r"when (?:does|will|is)|how (?:much )?long(?:er)?|until when|end date|কবে (?:বদলাবে|শেষ)|কখন বদলাবে|কতদিন|kobe (?:bodlabe|shesh)|koto din"
CORRECT=r"actually|correction|birth time|born at|জন্মসময়|জন্মসময়|জন্মের সময়|আসলে|jonmo shomoy"
CLOCK=r"\d{1,2}:\d{2}"
GREET=r"hi|hello|hey|thanks|thank you|how are you|নমস্কার|ধন্যবাদ|কেমন আছ(?:ো|েন)?"


def requested_relation(question):
    aliases={"mother":r"mother|মায়ের|মায়ের|আম্মুর|mayer","father":r"father|বাবার|babar",
             "partner":r"partner|wife|husband|spouse","sister":r"sister|বোনের|boner",
             "brother":r"brother|ভাইয়ের|ভাইয়ের|bhaiyer","child":r"child|son|daughter"}
    return next((role for role,words in aliases.items() if re.search(r"(?<!\w)(?:"+words+r")(?!\w)",question,re.I)),None)


def named_subject(question):
    """Resolve an explicit possessive name before using the current profile."""
    match=re.search(r"([^\W\d_]+)[’']s\s+(?:(?:birth|natal)\s+)?(?:chart|dasha|dasa)",question,re.I)
    if not match or re.fullmatch(r"mother|father|partner|wife|husband|sister|brother",match[1],re.I):
        return None
    return match[1].casefold()


def explicit_plan(question, active=False):
    q=question.casefold().strip()
    tasks=[task for task,pattern in terms.items() if re.search(pattern,q)]
    person="multiple" if re.search(MULTI,q) else "other" if re.search(OTHER,q) else "unspecified"
    correction = active and (re.search(CORRECT,q) or re.fullmatch(CLOCK+r"(?:\s*[ap]m)?",q))
    # A time may be written as 18:40 or in words, such as সন্ধ্যা ৬টা ৪০ মিনিট.
    clock=re.search(CLOCK,q) or BENGALI_TIME.search(q)
    if correction and (clock or not tasks):
        action="correct_time" if clock else "correct_other"
    elif re.search(NEXT,q) and (tasks or re.fullmatch(r"(?:what about |and |আর |what about her |what about him |then |তাহলে )?(?:"+NEXT+r")[?!.।\s]*",q)):
        action="next_year"
    elif (active or tasks) and re.search(BOUNDARY,q) and (re.search(r"chang|end|last|remain|period|দশা|শেষ|বদল|shesh|bodl|কতদিন|koto din",q)):
        action="boundary"
    else:
        action="new"
    if active and not tasks and (action!="new" or (person!="unspecified" and re.search(r"what about|and |আর |ওর",q))):
        tasks=["dasha"]
    if tasks:
        return Plan(tasks=tasks,person=person,action=action)
    if re.fullmatch(r"(?:"+GREET+r")[?.!।\s]*",q):
        return Plan(tasks=["ordinary"])
    return None


async def resolve_plan(question, active, token):
    plan=explicit_plan(question,active)
    if plan:
        return plan
    # Keep the classifier out of ordinary chat. Its closed list of specialist
    # tasks otherwise biases a small quantised model towards a calculation.
    domain_cue=r"astro|planet|horoscop|zodiac|celestial|birth|auspicious|calendar|lunar|marriage|wedding|graha|rash[iy]|kund|biye|puj[ao]|jyotish|গ্রহ|জন্ম|রাশি|পঞ্জ|লগ্ন|বিবাহ|মুহূর্ত|বিয়ে|বিয়ে"
    followup_cue=r"^(?:and |then|what about|how about|when |does (?:it|that)|why (?:then|that)|আর |তারপর|তাহলে|কবে|kobe|tarpor)"
    if not re.search(domain_cue,question,re.I) and not (active and re.search(followup_cue,question.strip(),re.I)):
        return Plan(tasks=["ordinary"])
    # No profile values, earlier responses, tool arguments or credentials enter the prompt.
    instruction=("Classify this message for a Bengali astrology assistant. Return the requested JSON only. "
                 "tasks lists all requested operations, ordinary for casual conversation. "
                 "person is other or multiple for another person's data. "
                 "boundary asks when a period changes. correct_time means a supplied correction. "
                 "Unclear personal references require clarify. A subject change starts a new task. "
                 f"Current topic: {'dasha' if active else 'none'}.")
    payload={"messages":[{"role":"system","content":instruction},{"role":"user","content":question}],
             "temperature":0,"max_tokens":100,
             "response_format":{"type":"json_schema","json_schema":{"name":"plan","schema":Plan.model_json_schema()}}}
    try:
        async with httpx.AsyncClient(timeout=8,trust_env=False) as client:
            response=await client.post("http://127.0.0.1:8099/v1/chat/completions",json=payload,
                                       headers={"Authorization":"Bearer "+token})
            response.raise_for_status()
            plan=Plan.model_validate_json(response.json()["choices"][0]["message"]["content"])
            if plan.tasks==["ordinary"]:
                return Plan(tasks=["ordinary"])
            if plan.action!="new" and not active:
                return Plan(tasks=plan.tasks,person=plan.person,action="clarify")
            return plan
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError,ValidationError):
        return Plan(tasks=["ordinary"],action="clarify")
