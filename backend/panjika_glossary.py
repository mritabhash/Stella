"""Source-linked bilingual lookup for explicit terminology questions."""
import re

SOURCE = "https://packolkata.imd.gov.in/panchang/en/explanation"
TERMS = [
    ("tithi|তিথি", "Tithi measures the Moon’s progress relative to the Sun. Each 12° of gain completes one tithi.", "সূর্যের তুলনায় চাঁদ ১২° এগোলে একটি তিথি শেষ হয়।"),
    ("nakshatra|নক্ষত্র", "The sidereal zodiac has 27 equal divisions. The Moon’s position in one of them identifies its nakshatra.", "নিরয়ণ রাশিচক্রের ২৭টি সমান ভাগের যে ভাগে চাঁদ থাকে, সেটিই তখন চাঁদের নক্ষত্র।"),
    ("karana|করণ", "A karana spans half a tithi, or 6° of the Moon’s gain on the Sun.", "এক তিথির অর্ধেক হল এক করণ। এই সময়ে সূর্যের তুলনায় চাঁদ ৬° এগোয়।"),
    ("yoga|যোগ", "Panjika yoga uses the sum of the sidereal longitudes of the Sun and Moon, divided into 27 equal sectors.", "সূর্য ও চাঁদের নিরয়ণ দ্রাঘিমা যোগ করে দেখা হয় ফলটি ২৭টি সমান ভাগের কোনটিতে পড়ছে। তা থেকেই পঞ্জিকার যোগ পাওয়া যায়।"),
]


def glossary_reply(question, language):
    if not re.search(r"meaning of|what is (?:a |an )?|define |মানে কী|বলতে কী|\sকী[?।]*$|mane ki", question, re.I):
        return None
    if re.search(r"today|tomorrow|\d|আজ|আগামী|my |আমার", question, re.I):
        return None
    bn = language != "en" or bool(re.search("[অ-হ]", question))
    matches = [b if bn else e for alias,e,b in TERMS if re.search(alias,question,re.I)]
    if matches:
        return "\n\n".join(matches + [f"[IMD · Rashtriya Panchanga]({SOURCE})"])
