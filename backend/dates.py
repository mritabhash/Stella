"""Read Gregorian dates and clock times written in Bengali or English, with either numeral system.

`normalise(text)` returns a copy for the date and time parsers in which every date it can read for
certain is written as YYYY-MM-DD and every time as HH:MM (24-hour), plus a list of the expressions it
could not settle. The caller keeps the original text for everything else: names, quotations and the
saved conversation are never rewritten.

Nothing is guessed. A numeric date such as 05/12/2026 could be 5 December or 12 May, so it is
reported, not chosen. A Bengali calendar month (বৈশাখ ...) belongs to another calendar, which this
module does not convert. "৭টা" without সকাল, বিকেল or রাত could be morning or evening.
"""
import re
from dataclasses import dataclass
from datetime import date, timedelta

BENGALI_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# য়, ড় and ঢ় can be typed as one character or as a letter with a nukta; names match either.
NUKTA = (("য়", "য়"), ("ড়", "ড়"), ("ঢ়", "ঢ়"))


def spellings(word):
    one = two = word
    for single, pair in NUKTA:
        one, two = one.replace(pair, single), two.replace(single, pair)
    return {one, two}


def either(words):
    """A regular expression alternative for the words, in both spellings, longest first."""
    return "|".join(sorted({re.escape(s) for word in words for s in spellings(word)}, key=len, reverse=True))

DIGIT = "[0-9০-৯]"

MONTHS = {
    1: ("january", "jan", "জানুয়ারি", "জানুয়ারী", "জানুয়ারি", "জানুয়ারী"),
    2: ("february", "feb", "ফেব্রুয়ারি", "ফেব্রুয়ারী", "ফেব্রুয়ারি", "ফেব্রুয়ারী"),
    3: ("march", "mar", "মার্চ"),
    4: ("april", "apr", "এপ্রিল"),
    5: ("may", "মে"),
    6: ("june", "jun", "জুন"),
    7: ("july", "jul", "জুলাই"),
    8: ("august", "aug", "আগস্ট", "অগাস্ট", "অগস্ট", "আগষ্ট"),
    9: ("september", "sept", "sep", "সেপ্টেম্বর"),
    10: ("october", "oct", "অক্টোবর"),
    11: ("november", "nov", "নভেম্বর"),
    12: ("december", "dec", "ডিসেম্বর"),
}
MONTH_NUMBER = {spelling: number for number, names in MONTHS.items() for name in names for spelling in spellings(name)}
# Months of the Bengali calendar. Converting them needs a regional calendar method (West Bengal
# and Bangladesh differ), so they are reported rather than read.
BENGALI_CALENDAR_MONTHS = ("বৈশাখ", "জ্যৈষ্ঠ", "জ্যৈষ্ঠ", "আষাঢ়", "আষাঢ়", "শ্রাবণ", "ভাদ্র", "আশ্বিন", "কার্তিক",
                           "অগ্রহায়ণ", "অগ্রহায়ণ", "পৌষ", "মাঘ", "ফাল্গুন", "চৈত্র")

# Longest names first, so "sept" is not read as "sep" followed by "t".
MONTH = "(?:" + either(MONTH_NUMBER) + ")"
ORDINAL = "(?:ই|শে|লা|রা|ঠা|st|nd|rd|th)?"
# A name or number must not continue into a letter or digit of either script.
EDGE_BEFORE = r"(?<![0-9০-৯A-Za-zঀ-৿])"
EDGE_AFTER = r"(?![0-9০-৯A-Za-zঀ-৿])"

DATE_FORMS = [
    # 2026-12-05, 2026/12/05
    ("iso", rf"(?P<iy>{DIGIT}{{4}})(?P<isep>[-/.])(?P<im>{DIGIT}{{1,2}})(?P=isep)(?P<id>{DIGIT}{{1,2}})"),
    # 05/12/2026, 13-10-1999, 5.12.2026
    ("numeric", rf"(?P<first>{DIGIT}{{1,2}})(?P<nsep>[-/.])(?P<second>{DIGIT}{{1,2}})(?P=nsep)(?P<ny>{DIGIT}{{4}})"),
    # 1999 সালের 13 অক্টোবর
    ("year first", rf"(?P<yy>{DIGIT}{{4}})\s*(?:সালের|সনের|সাল|সন)?\s*,?\s*(?P<yd>{DIGIT}{{1,2}}){ORDINAL}\s*(?P<ym>{MONTH})"),
    # 5 December 2026, ৫ই ডিসেম্বর, ২০২৬
    ("day first", rf"(?P<dd>{DIGIT}{{1,2}}){ORDINAL}\s*(?:of\s+)?(?P<dm>{MONTH})\.?\s*,?\s*(?P<dy>{DIGIT}{{4}})(?:\s*(?:সালের|সাল|সনের|সন))?"),
    # December 5, 2026
    ("month first", rf"(?P<mm>{MONTH})\.?\s+(?P<md>{DIGIT}{{1,2}})(?:st|nd|rd|th)?\s*,?\s*(?P<my>{DIGIT}{{4}})"),
]
FIELDS = {"iso": ("iy", "im", "id"), "year first": ("yy", "ym", "yd"), "day first": ("dy", "dm", "dd"), "month first": ("my", "mm", "md")}
DATE = re.compile("|".join(f"(?P<f{i}>{EDGE_BEFORE}{pattern}{EDGE_AFTER})" for i, (_, pattern) in enumerate(DATE_FORMS)), re.I)
CALENDAR_MONTH = re.compile(rf"{DIGIT}{{1,2}}\S*\s*(?:{either(BENGALI_CALENDAR_MONTHS)})|(?:{either(BENGALI_CALENDAR_MONTHS)})\s*{DIGIT}")

# Parts of the day in Bengali, and how each turns an hour on a 12-hour clock into 24-hour time.
# Parts of the day, as the developer defined them on 2026-12-05: প্রভাত and ভোর dawn, সকাল morning,
# দুপুর late morning, বিকেল afternoon, সন্ধ্যা evening, রাত night. The hour ranges were checked against
# teaching sources (UT Austin, Omniglot, Basic Bangla), which give them as approximate, and confirmed by the developer.
PERIOD_NAMES = {
    "প্রভাত": "dawn", "প্রভাতে": "dawn", "ভোর": "dawn", "ভোরে": "dawn",
    "সকাল": "morning", "সকালে": "morning",
    "দুপুর": "late morning", "দুপুরে": "late morning",
    "বিকেল": "afternoon", "বিকাল": "afternoon", "বিকেলে": "afternoon", "বিকালে": "afternoon",
    "সন্ধ্যা": "evening", "সন্ধ্যায়": "evening", "সন্ধে": "evening", "সন্ধেবেলা": "evening",
    "রাত": "night", "রাতে": "night", "রাত্রি": "night", "রাত্রে": "night",
}
# The hours each part of the day can name, read on a 12-hour clock, and the 24-hour hour each one is.
# Any other hour with that part of the day (দুপুর ৭টা, সকাল ১২টা) is asked about, not guessed.
HOURS = {
    "dawn": {h: h for h in (3, 4, 5, 6)},
    "morning": {h: h for h in range(4, 12)},
    "late morning": {11: 11, 12: 12, 1: 13, 2: 14, 3: 15},
    "afternoon": {h: h + 12 for h in range(2, 7)},
    "evening": {h: h + 12 for h in range(5, 10)},
    "night": {7: 19, 8: 20, 9: 21, 10: 22, 11: 23, 12: 0, 1: 1, 2: 2, 3: 3, 4: 4},
}
PERIODS = {spelling: part for name, part in PERIOD_NAMES.items() for spelling in spellings(name)}
PERIOD = "(?:(?P<following>দিবাগত)\s*)?(?P<period>" + either(PERIODS) + ")"
QUARTER = "(?P<quarter>" + either(("সাড়ে", "সোয়া", "সওয়া", "পৌনে")) + ")"
BENGALI_TIME = re.compile(
    rf"{EDGE_BEFORE}(?:{PERIOD}\s*)?(?:{QUARTER}\s*)?(?P<hour>{DIGIT}{{1,2}})\s*(?:টা(?:য়|য়|র)?|টে)"
    rf"(?:\s*(?P<minute>{DIGIT}{{1,2}})\s*(?:মিনিট|মি\.?)(?:ে|এ)?)?")
CLOCK = re.compile(rf"{EDGE_BEFORE}(?:{PERIOD}\s*)?(?P<hour>{DIGIT}{{1,2}}):(?P<minute>{DIGIT}{{2}})(?![0-9০-৯:])")


DATE_REASONS = {"day or month", "bengali calendar", "no such date"}
TIME_REASONS = {"morning or evening", "no such time", "which date"}


@dataclass(frozen=True)
class Unsettled:
    """An expression that looks like a date or time but cannot be read without asking."""
    original: str
    reason: str  # "day or month", "bengali calendar", "morning or evening", "no such date", "no such time", "which date"
    choices: tuple = ()


def digits(text):
    """Bengali digits to ASCII; nothing else changes."""
    return text.translate(BENGALI_DIGITS)


def _date(match):
    form = next(name for i, (name, _) in enumerate(DATE_FORMS) if match.group(f"f{i}"))
    if form == "numeric":
        year, first, second = (int(digits(match[key])) for key in ("ny", "first", "second"))
        options = []
        for day, month in ((first, second), (second, first)):
            try:
                options.append(date(year, month, day))
            except ValueError:
                pass
        options = list(dict.fromkeys(options))
        if len(options) == 1:
            return options[0]
        return Unsettled(match.group(0), "day or month" if options else "no such date", tuple(options))
    year, month, day = (match[key] for key in FIELDS[form])
    month = int(digits(month)) if form == "iso" else MONTH_NUMBER[month.lower()]
    try:
        return date(int(digits(year)), month, int(digits(day)))
    except ValueError:
        return Unsettled(match.group(0), "no such date")


def _hour(hour, period):
    """24-hour value of an hour on a 12-hour clock in a named part of the day, or None if it does not fit."""
    return HOURS.get(period, {}).get(hour)


def _bengali_time(match):
    hour = int(digits(match["hour"]))
    minute = int(digits(match["minute"])) if match["minute"] else 0
    quarter = match["quarter"]
    if quarter:
        if match["minute"] or not 1 <= hour <= 12:
            return Unsettled(match.group(0), "no such time")
        minute = 45 if quarter == "পৌনে" else 30 if quarter.startswith("সা") else 15
        hour = (hour - 1 or 12) if quarter == "পৌনে" else hour
    if minute > 59:
        return Unsettled(match.group(0), "no such time")
    period = PERIODS.get(match["period"] or "")
    if not period:
        if not 1 <= hour <= 12:
            return Unsettled(match.group(0), "no such time")
        return Unsettled(match.group(0), "morning or evening",
                         (f"{hour % 12:02d}:{minute:02d}", f"{hour % 12 + 12:02d}:{minute:02d}"))
    value = _hour(hour, period)
    if value is None:
        return Unsettled(match.group(0), "no such time")
    return f"{value:02d}:{minute:02d}"


def _clock(match):
    hour, minute = int(digits(match["hour"])), int(digits(match["minute"]))
    period = PERIODS.get(match["period"] or "")
    if period and hour <= 12:
        hour = _hour(hour, period)
    elif period and hour > 12 and _hour(hour - 12, period) != hour:
        hour = None  # সকাল ১৮:০০ contradicts itself.
    if hour is None or hour > 23 or minute > 59:
        return Unsettled(match.group(0), "no such time")
    return f"{hour:02d}:{minute:02d}"


def _replace(text, pattern, read, unsettled):
    def swap(match):
        value = read(match)
        if isinstance(value, Unsettled):
            unsettled.append(value)
            return match.group(0)
        return value.isoformat() if isinstance(value, date) else value
    return pattern.sub(swap, text)


def _night(reader, found, dated, shift):
    """Wrap a time reader so that a night time after midnight is tied to the right date.

    Bengali counts the night with the day before it: "২ ডিসেম্বর রাত ২টা" is usually 02:00 on 3 December,
    but some people mean 2 December. দিবাগত রাত says plainly that it is the night after the day, so the date
    moves forward. Without it, a night time after midnight beside a date is asked about.
    """
    def read(match):
        value = reader(match)
        if not isinstance(value, str) or PERIODS.get(match["period"] or "") != "night" or int(value[:2]) > 4:
            return value
        if match["following"]:
            if len(found) == 1:
                shift.append(found[0])
                return value
            return Unsettled(match.group(0), "which date", (value,))
        if found or dated:
            return Unsettled(match.group(0), "which date",
                             (value, found[0], found[0] + timedelta(days=1)) if len(found) == 1 else (value,))
        return value
    return read


def normalise(text, dated=False):
    """(text for the date and time parsers, [Unsettled]) — see the module description.

    `dated` says a date for the same event was given elsewhere, such as an earlier message or a
    saved profile, so a night time after midnight needs the same care as one written beside a date.
    """
    unsettled = [Unsettled(m.group(0), "bengali calendar") for m in CALENDAR_MONTH.finditer(text)]
    found = []

    def dates(match):
        value = _date(match)
        if isinstance(value, date):
            found.append(value)
        return value
    text = _replace(text, DATE, dates, unsettled)
    shift = []
    text = _replace(text, BENGALI_TIME, _night(_bengali_time, found, dated, shift), unsettled)
    text = _replace(text, CLOCK, _night(_clock, found, dated, shift), unsettled)
    if shift:
        text = text.replace(shift[0].isoformat(), (shift[0] + timedelta(days=1)).isoformat(), 1)
    return digits(text), unsettled


def question(unsettled, bn):
    """One short question that settles the first unsettled expression."""
    item = unsettled[0]
    shown = item.original if bn else digits(item.original)
    if item.reason == "day or month":
        first, second = item.choices
        if bn:
            return f"{shown} বলতে কোন তারিখ বোঝাচ্ছেন: {bengali_date(first)}, না {bengali_date(second)}? তারিখটি ২০২৬-১২-০৫ আকারে লিখতে পারেন।"
        return f"Does {shown} mean {first.day} {first:%B %Y} or {second.day} {second:%B %Y}? You can also write it as YYYY-MM-DD."
    if item.reason == "morning or evening":
        if bn:
            return f"{shown} কি সকালের, না সন্ধ্যার? সকাল, বিকেল বা রাত যোগ করে লিখুন, অথবা ২৪ ঘণ্টার সময় দিন, যেমন {item.choices[1]}।"
        return f"Is {shown} in the morning or the evening? Please give the time as {item.choices[0]} or {item.choices[1]}."
    if item.reason == "bengali calendar":
        return ("বঙ্গাব্দের তারিখ এখনও খ্রিস্টাব্দে রূপান্তর করা যায় না। খ্রিস্টাব্দের তারিখটি দিন, যেমন ২০২৬-১২-০৫।" if bn else
                "Dates in the Bengali calendar cannot be converted yet. Please give the Gregorian date, such as 2026-12-05.")
    if item.reason == "which date":
        clock = item.choices[0]
        if len(item.choices) == 3:
            same, following = item.choices[1], item.choices[2]
            if bn:
                return (f"{shown} বলতে কি {bengali_date(same)} {clock}, না {bengali_date(same)} দিবাগত রাত, অর্থাৎ "
                        f"{bengali_date(following)} {clock}? তারিখ ও সময় একসঙ্গে লিখুন, যেমন {following.isoformat()} {clock}।")
            return (f"Does {shown} mean {clock} on {same.day} {same:%B %Y}, or the night after it, {clock} on "
                    f"{following.day} {following:%B %Y}? Please write the date and time together, such as {following.isoformat()} {clock}.")
        return (f"{shown} মধ্যরাতের পরের সময়। কোন তারিখের, তা বোঝাতে তারিখ ও সময় একসঙ্গে লিখুন, যেমন ২০২৬-১২-০৩ {clock}।" if bn else
                f"{shown} is after midnight. Please write the date and time together, such as 2026-12-03 {clock}, so the date is clear.")
    if item.reason == "no such time":
        return f"{shown} সময়টি বোঝা গেল না। সময়টি আবার লিখুন, যেমন সকাল ৭টা ৩০ মিনিট।" if bn else f"{shown} is not a valid time. Please write it again, such as 07:30."
    return f"{shown} তারিখটি ক্যালেন্ডারে নেই। তারিখটি আবার লিখুন।" if bn else f"{shown} is not a date in the calendar. Please check it and write it again."


def bengali_date(value):
    name = next(n for n in MONTHS[value.month] if "ঀ" <= n[0] <= "৿")
    return f"{value.day} {name} {value.year}".translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
