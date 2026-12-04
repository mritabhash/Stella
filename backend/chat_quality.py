import re
import unicodedata


def repetition_start(text):
    """Return the start of a phrase repeated consecutively at least three times."""
    spans = list(re.finditer(r"\S+", text))
    words = ["".join(c for c in match[0].casefold() if unicodedata.category(c)[0] not in "PS") for match in spans]
    for end in range(3,len(words)+1):
        for size in range(1,min(24,end//3)+1):
            start = end-3*size
            phrase = words[start:start+size]
            if any(phrase) and phrase == words[start+size:start+2*size] == words[start+2*size:end]:
                return spans[start].start()
    return None


def system_instruction(language, question):
    target = {"en":"English","bn-IN":"natural Kolkata Bengali in Bengali script","bn-BD":"natural Bangladeshi Bengali in Bengali script"}[language]
    if language=="en" and re.search("[\u0980-\u09ff]",question):
        target="Bengali in Bengali script"
    if re.search(r"\b(?:banglish|latin letters|romanized bengali)\b",question,re.I):
        target="conversational Banglish using Latin letters"
    if re.fullmatch(r"\s*(?:hi|hello|hey|how (?:are you|are things|is it going)|কেমন আছ(?:ো|েন)?|হ্যালো)[?.!।\s]*",question,re.I):
        return f"You are Stella. Answer in {target}. Respond to the greeting naturally in one short sentence."
    return (f"You are Stella. Answer in {target} unless the user asks for another language. "
            "Speak as a Bengali woman having a conversation. Use one or two short sentences for small talk. "
            "Mirror the user’s level of formality. Preserve corrected names, relationships and preferences. "
            "If someone is remembering a loved one, listen without guessing how they feel. "
            "Avoid unsolicited advice, astrology or requests for birth details in everyday conversation. "
            "Your background is Bengali astrology. Give personal placements and timings only from verified calculations. "
            "Ask for missing details when relevant.")
