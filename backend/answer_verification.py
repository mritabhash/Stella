"""Visible model text is checked before release; trusted engine renderers are separate."""
import re
import unicodedata
from .chat_quality import repetition_start

CLAIMS = [
    r"https?://|www\.|\[[\d০-৯]+\]|doi\s*:|according to (?:the )?(?:IMD|Panjika|ephemeris)|সূত্র\s*[:：]",
    r"\b\d{4}[-/]\d{1,2}|\b\d{1,2}[:/]\d{2}\b|\b(?:1[5-9]|20|21)\d{2}\b|\d+(?:\.\d+)?\s*(?:°|degrees?|ডিগ্রি)",
    r"\b(?:moon|sun|mars|mercury|jupiter|venus|saturn|rahu|ketu|ascendant|lagna|rising sign)\b.{0,65}\b(?:aries|taurus|gemini|cancer|leo|virgo|libra|scorpio|sagittarius|capricorn|aquarius|pisces|house)\b",
    r"(?:চন্দ্র|চাঁদ|সূর্য|লগ্ন|মঙ্গল|বুধ|শুক্র|বৃহস্পতি|শনি).{0,48}(?:মেষ|বৃষ|মিথুন|কর্কট|সিংহ|কন্যা|তুলা|বৃশ্চিক|ধনু|মকর|কুম্ভ|মীন|ভাবে)",
    r"\b(?:your|current|next)\b.{0,38}\b(?:mahadasha|antardasha|tithi|nakshatra)\b.{0,35}\b(?:is|will be|begins|ends)\b",
    r"(?:তোমার|আপনার|আজকের).{0,25}(?:দশা|তিথি|নক্ষত্র).{0,18}(?:হল|হলো|শুরু|শেষ|চলছে)",
    r"(?:guaranteed|certainly|definitely|নিশ্চিতভাবেই).{0,70}(?:pregnan|profit|recover|marry|death|die|মৃত্যু|বিয়ে|লাভ)",
]
UNSUPPORTED = re.compile("|".join(CLAIMS),re.I|re.S)


def normalized_claim(text):
    """Match equivalent decimal scripts and compatibility forms without changing display text."""
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c
                   for c in unicodedata.normalize("NFKC", text))


def limitation(language, question):
    if language.startswith("bn") or re.search("[\u0980-\u09ff]",question):
        return "এই তথ্যের পক্ষে যাচাই করা হিসাব বা সূত্র আমার কাছে নেই। কোন তারিখ, জায়গা বা জন্মছক নিয়ে জানতে চান?"
    return "I don’t have a verified calculation or source for that claim. Which date, place or birth chart would you like me to check?"


async def verified_chunks(deltas, language, question):
    """Hold each sentence until a following word confirms its boundary."""
    pending = ""
    full = ""
    async for delta in deltas:
        pending += delta
        full += delta
        if repetition_start(full) is not None or UNSUPPORTED.search(normalized_claim(pending)):
            yield limitation(language,question)
            return
        boundaries = list(re.finditer(r"(?<=[!?।.])\s+(?=\S)",pending))
        if boundaries:
            split = boundaries[-1].end()
            yield pending[:split]
            pending = pending[split:]
    if pending:
        yield pending
