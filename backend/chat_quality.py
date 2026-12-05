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


# The model server gives each conversation 4096 tokens, shared by the instruction, history and reply.
CONTEXT_TOKENS, REPLY_TOKENS, IMAGE_TOKENS = 4096, 320, 1100


def estimated_tokens(text):
    """A deliberately high estimate for Qwen. Bengali needs about 1.1 tokens a character and up to 1.6 for Bengali numerals; English about 0.2."""
    letters = sum(c.isascii() and (c.isalpha() or c == " ") for c in text)
    other = sum(c.isascii() for c in text) - letters
    numerals = sum(c.isdigit() and not c.isascii() for c in text)
    return 8 + letters / 3 + other + .55 * (len(text.encode()) - letters - other) + numerals / 2


def fit_history(messages, instruction, image=False):
    """Drop the oldest turns until the rest fits the model. The latest message always stays."""
    room = CONTEXT_TOKENS - REPLY_TOKENS - IMAGE_TOKENS * image - estimated_tokens(instruction)
    kept = len(messages) - 1
    room -= estimated_tokens(messages[kept]["content"])
    while kept and (room := room - estimated_tokens(messages[kept - 1]["content"])) >= 0:
        kept -= 1
    # An answer without its question would mislead the model.
    while kept < len(messages) - 1 and messages[kept]["role"] != "user":
        kept += 1
    return messages[kept:]
