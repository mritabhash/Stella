"""Decide when a chat question asks for an explanation, and answer it from the knowledge library.

The records, their sources and their permissions live in backend/knowledge.
"""
import re

from .knowledge import Library

LIBRARY = Library()
PASSAGES = LIBRARY.passages
LETTER = r"[\wঀ-৿]"

EXPLANATION = re.compile(
    r"meaning of|\bwhat(?: is| are|[’']s) |\bwhat (?:does|do) .*\bmean\b|\b(?:define|explain|describe) |tell me about |"
    r"\bhow (?:is|are|do|does|many|long) |\bwhy (?:is|are|do|does) |\bdifference between |^\s*(?:is|are|do|does) |"
    r"\bwhen (?:does|do) (?:a|the) (?:\w+ )?day (?:begin|start)|"
    r"মানে ক[িী]|বলতে ক[িী]|\sক[িী]\s*[?।]*$|কাকে বলে|কীভাবে|কিভাবে|কেন|ব্যাখ্যা|বুঝিয়ে|কয়টি|কয়টা|কখন শুরু|পার্থক্য|কোন দিনের|"
    r"mane ki|\bki\s*\??$|kake bole|bujhiye|kibhabe|\bkeno\b", re.I)
# A date, place or person asks for a calculated value. An explanation must not answer it.
CALCULATION = re.compile(
    r"\d|today|tomorrow|yesterday|tonight|\b(?:now|current|currently|next|left|remaining|born)\b|\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|"
    r"\bthis (?:morning|evening|week|month)\b|\b(?:my|our|his|her|their|amar|amader|aj|ajker|ekhon)\b|"
    r"\b(?:tithi|nakshatra|karana|yoga) (?:of|for|on|at|during|when)\b|\w[’']s (?:birth )?(?:tithi|nakshatra|karana|yoga)\b|"
    rf"আজ|আগামী|এখন|গতকাল|পরশু|বর্তমান|আমার|আমাদের|(?<!{LETTER})কাল(?:কের)?(?!{LETTER})", re.I)
# A named day asks for that day's value. Only days people commonly ask about are listed, so "the X tithi" is also
# treated as a named day unless X is one of the words that describe the term itself.
NAMED_DAY = re.compile(
    r"\b(?:christmas|easter|new year|diwali|deepavali|dipabali|holi|dol|eid|puj[ao]s?|janmashtami|saraswati|lakshmi|shivratri|poila|pohela|"
    r"birthday|anniversary|wedding|marriage|festival|solstice|equinox|eclipse|"
    r"january|february|april|june|july|august|september|october|november|december)\b|"
    r"\bthe (?!(?:[\w’'-]+ )*?(?:of|a|an|and|between|word|term|concept|panjika|panchanga?|vedic|hindu|lunar|calendar|astrological|fixed|"
    r"movable|repeating) (?:tithi|nakshatra|karana|yoga)\b)(?:[\w’'-]+ )+?(?:tithi|nakshatra|karana|yoga)\b|"
    r"পুজো|পূজা|বড়দিন|বড়দিন|জন্মদিন|নববর্ষ|বৈশাখ|দীপাবলি|কালীপুজো|জন্মাষ্টমী|শিবরাত্রি|দোলের|ঈদ|বিয়ে|বিয়ে|বিবাহ|গ্রহণ", re.I)
BARE_YOGA = re.compile(
    r"\s*(?:(?:what is|define|explain)(?: the)?(?: meaning of)? (?:a )?yoga|what does yoga mean|yoga mane ki|"
    r"যোগ(?:ের)? (?:মানে |বলতে )?ক[িী](?: বোঝায়)?)\s*[?।.!]*\s*", re.I)
CLARIFY_EN = "Do you mean yoga in the Panjika, or the exercise practice? For the calendar term, ask “What is Panjika yoga?”"
CLARIFY_BN = "পঞ্জিকার যোগ, নাকি যোগব্যায়াম বা অন্য কোনও অর্থ জানতে চান? পঞ্জিকার অর্থটি জানতে লিখুন “পঞ্জিকার যোগ কী?”"

retrieve = LIBRARY.retrieve
resolve_citation = LIBRARY.resolve


def render(passages, bengali):
    """Explanations followed by each distinct source of those same records."""
    links = dict.fromkeys(f"[{p.source_title}]({p.source_url})" for p in passages)
    return "\n\n".join([p.text(bengali) for p in passages] + list(links))


def glossary_reply(question, language, character):
    """Return ``(text, passages)``, or None when this is not a glossary question.

    A clarification has text and no passages.
    """
    if not EXPLANATION.search(question) or CALCULATION.search(question) or NAMED_DAY.search(question):
        return None
    bengali = language != "en" or bool(re.search("[অ-হ]", question))
    passages = retrieve(question, character)
    if passages:
        return render(passages, bengali), passages
    if BARE_YOGA.fullmatch(question) and resolve_citation("panjika-glossary:yoga", character):
        return (CLARIFY_BN if bengali else CLARIFY_EN), []
    return None
