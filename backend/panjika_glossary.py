"""Character-scoped, source-linked bilingual lookup for explicit terminology questions.

Every explanation is wording authored for this application. ``source_url`` is the external
reference for the concept, not the origin of the text. The IMD page is marked all rights
reserved, so its own wording must not be copied into these records.
"""
import re
from dataclasses import dataclass

# Python's \w omits Bengali vowel signs, so word edges need the whole Bengali block.
LETTER = r"[\w\u0980-\u09FF]"
BN_ENDING = "(?:র|ের|ে|তে|কে|ও|টি|টির|টা|টার|গুলি|গুলির|গুলো|গুলোর)?"


@dataclass(frozen=True)
class Passage:
    id: str  # Permanent: never derive it from aliases, wording or source.
    concept: str
    characters: frozenset[str]
    alias: str
    en: str
    bn: str
    source_title: str
    source_url: str
    authorship: str = "application-authored summary"
    ambiguous: bool = False  # The word alone has common meanings outside the Panjika.

    def text(self, bengali):
        return self.bn if bengali else self.en

    def named_in(self, question):
        return re.search(f"(?<!{LETTER})(?:{self.alias})(?!{LETTER})", question, re.I) is not None


STELLA = frozenset({"stella"})
IMD = {"source_title": "IMD · Rashtriya Panchanga",
       "source_url": "https://packolkata.imd.gov.in/panchang/en/explanation"}

PASSAGES = {p.id: p for p in (
    Passage("panjika-glossary:tithi", "tithi", STELLA,
            f"tithi[sr]?|তিথি{BN_ENDING}",
            "Tithi measures the Moon’s progress relative to the Sun. Each 12° of gain completes one tithi.",
            "সূর্যের তুলনায় চাঁদ ১২° এগোলে একটি তিথি শেষ হয়।", **IMD),
    Passage("panjika-glossary:nakshatra", "nakshatra", STELLA,
            f"nakshatra[sr]?|(?:জন্ম)?নক্ষত্র{BN_ENDING}",
            "The sidereal zodiac has 27 equal divisions. The Moon’s position in one of them identifies its nakshatra.",
            "নিরয়ণ রাশিচক্রের ২৭টি সমান ভাগের যে ভাগে চাঁদ থাকে, সেটিই তখন চাঁদের নক্ষত্র।", **IMD),
    Passage("panjika-glossary:karana", "karana", STELLA,
            # করণ কারক is the instrumental case in Bengali grammar.
            rf"karana[sr]?|করণ{BN_ENDING}(?!\s*কারক)",
            "A karana spans half a tithi, or 6° of the Moon’s gain on the Sun.",
            "এক তিথির অর্ধেক হল এক করণ। এই সময়ে সূর্যের তুলনায় চাঁদ ৬° এগোয়।", **IMD),
    Passage("panjika-glossary:yoga", "yoga", STELLA,
            f"yoga[sr]?|যোগ{BN_ENDING}",
            "Panjika yoga uses the sum of the sidereal longitudes of the Sun and Moon, divided into 27 equal sectors.",
            "সূর্য ও চাঁদের নিরয়ণ দ্রাঘিমা যোগ করে দেখা হয় ফলটি ২৭টি সমান ভাগের কোনটিতে পড়ছে। তা থেকেই পঞ্জিকার যোগ পাওয়া যায়।",
            ambiguous=True, **IMD),
)}

PANJIKA_CONTEXT = re.compile(r"pa[nm]ji[kq]a|ponjika|panchang|jyotish|astrolog|পঞ্জিকা|পঞ্জীকা|পঞ্চাঙ্গ|জ্যোতিষ", re.I)
DEFINITION = re.compile(r"meaning of|what (?:is|are) |what (?:does|do) .*\bmean\b|\b(?:define|explain) |"
                        r"মানে কী|বলতে কী|\sকী[?।]*$|mane ki", re.I)
# A date, place or person asks for a calculated value. A definition must not answer it.
CALCULATION = re.compile(
    r"\d|today|tomorrow|yesterday|tonight|\b(?:now|current|currently)\b|\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|"
    r"\bthis (?:morning|evening|week|month)\b|\b(?:my|our|his|her|their|amar|amader|aj|ajker|ekhon)\b|"
    r"\b(?:tithi|nakshatra|karana|yoga) (?:of|for|on|at)\b|"
    rf"আজ|আগামী|এখন|গতকাল|পরশু|বর্তমান|আমার|আমাদের|(?<!{LETTER})কাল(?:কের)?(?!{LETTER})", re.I)
BARE_AMBIGUOUS = re.compile(
    r"\s*(?:(?:what is|define|explain)(?: the)?(?: meaning of)? (?:a )?yoga|what does yoga mean|yoga mane ki|"
    r"যোগ(?:ের)? (?:মানে |বলতে )?কী(?: বোঝায়)?)\s*[?।.!]*\s*", re.I)
CLARIFY_EN = "Do you mean yoga in the Panjika, or the exercise practice? For the calendar term, ask “What is Panjika yoga?”"
CLARIFY_BN = "পঞ্জিকার যোগ, নাকি যোগব্যায়াম বা অন্য কোনও অর্থ জানতে চান? পঞ্জিকার অর্থটি জানতে লিখুন “পঞ্জিকার যোগ কী?”"


def retrieve(question, character):
    """Passages visible to ``character`` whose term is named in ``question``."""
    named = [p for p in PASSAGES.values() if character in p.characters and p.named_in(question)]
    in_context = PANJIKA_CONTEXT.search(question) or any(not p.ambiguous for p in named)
    return [p for p in named if in_context or not p.ambiguous]


def resolve_citation(citation_id, character):
    """Resolve a stable passage id, or None when unknown or outside the character's scope."""
    passage = PASSAGES.get(citation_id)
    return passage if passage and character in passage.characters else None


def render(passages, bengali):
    """Explanations followed by each distinct source of those same records."""
    links = dict.fromkeys(f"[{p.source_title}]({p.source_url})" for p in passages)
    return "\n\n".join([p.text(bengali) for p in passages] + list(links))


def glossary_reply(question, language, character):
    """Return ``(text, passages)``, or None when this is not a glossary question.

    A clarification has text and no passages.
    """
    if not DEFINITION.search(question) or CALCULATION.search(question):
        return None
    bengali = language != "en" or bool(re.search("[অ-হ]", question))
    passages = retrieve(question, character)
    if passages:
        return render(passages, bengali), passages
    if BARE_AMBIGUOUS.fullmatch(question) and any(
            p.ambiguous and character in p.characters and p.named_in(question) for p in PASSAGES.values()):
        return (CLARIFY_BN if bengali else CLARIFY_EN), []
    return None
