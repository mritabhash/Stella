# KNOWN ISSUES

Some unsupported questions still reach free-form inference. Four city presets, limited Banglish variants and exact recorded birth times constrain profile consultations. Historical location ambiguity and method validation require broader coverage. Existing FastAPI test client emits one deprecation warning.

Accounts (B01-AUTH-001, not independently reviewed):

- No sign-in screen exists. Anonymous chat stays available unless STELLA_REQUIRE_LOGIN=1 is set.
- The calculation service on port 8001 does not check user sessions. It stores no user data.
- Someone who knows a username can block its sign-in for 15 minutes with five wrong passwords.
- The chat limit is counted in one process and resets when that process restarts.
- The database and its backups are not encrypted. Protect them with Windows account permissions and disk encryption.
- Restoring accounts: deletions are reapplied from the erasure record. The accounts database and the record now name each other and count changes together, so a lost, blank, replaced or older record stops the accounts (503) and refuses a restore instead of being recreated empty. Keep copies made with `copy-erasure-record` on another disk. If every copy is lost, `restore --without-verified-erasure-record` withdraws all passwords, and records deleted after the backup can return; the operator must reconcile them with their owners. Anything deleted before 4f94d9c can still return.
- Restoring accounts: profile corrections and new accounts made after the backup are lost. Backups and the replaced database still contain deleted data until the operator deletes those files.
- If a browser stores the bearer token, a script injection bug could expose it. Decide where to keep it when the sign-in screen is built.

Daily Panjika: cities outside Kolkata, Dhaka, London and Sydney must be written in English after "in", "for" or "at", with a capital letter. "Now" asks for a date, because the daily result describes sunrise rather than the current moment.

Knowledge library (K01-LIB-001, not independently reviewed):

- All 20 passages cite one page. No subject expert or native Bengali speaker has reviewed them.
- Questions that describe a concept without naming it can miss, such as “Why do sidereal and tropical positions differ?”. A question about a tithi after midnight gets the general tithi definition.
- A definition question that names a city is treated as a calculation and asks for a date.
- Sources record a region and a tradition, but retrieval does not filter by them. Add this before a second tradition is loaded.
- নক্ষত্র also means star in ordinary Bengali and always returns the Panjika meaning.

Automatic tests (OPS-CI-001):

- The frontend does not build from a fresh clone. src/palmOverlay.js imports the palm reader's code and model weights from ai/third_party, which is not in the repository. The workflow uses placeholders for those two files, so it does not check the palm reader.
- The artwork in public/ is not in the repository either. A build from a clone succeeds, but its pages have no images.
- The workflow does not cover the language model, voice, GPU or a real browser.

City wording (REVIEW-FIX-001):

- Only the nearest words on each side of a city are checked. A second place elsewhere in the message, in lower case or in Bengali, can still be missed. The reply always names the city it used.
- Stella now asks again for some clear requests, such as “my aunt in Kolkata”, because an unfamiliar word beside a city might change which place is meant.

Named days (REVIEW-FIX-002): Stella recognises common English and Bengali festival and occasion names. Others, such as দোলপূর্ণিমা, can still get a definition of the term in Bengali. She cannot look up festival dates, so she asks for the date.

Long conversations (B01-CAP-001): when a conversation is too long for the model, Stella answers from its latest turns and silently leaves out the oldest ones. The token count is an estimate; if the model still refuses, the user is told the message is too long. Images are given a fixed allowance that was not measured.

Voice under load (B01-CAP-002, B01-VOICE-001): recordings are transcribed one at a time, about 4 seconds each for a 6-second clip, and up to six are held in turn. With five people speaking at once, the last waits about 21 seconds. A seventh recording at the same moment is still refused, and the app shows that as "Local transcription unavailable" and loses it. The app gives no sign that a recording is waiting. The speech model stays loaded, using memory, once anyone has used voice.

Pictures (B01-IMG-001, B01-IMG-002): the app now shrinks large photos before sending them, so phone photos up to 20 MB are accepted. HEIC photos, the iPhone's default, are still refused, because most browsers cannot read them. Shrinking takes about a second and the app shows only its usual progress bar. A photo sent unchanged keeps its embedded details, such as location, until the service re-encodes it; a shrunk one does not carry them. In long Bengali conversations a picture leaves room for little or no earlier conversation.

Dates and times in Bengali (P1-NUM-001): two-digit years, Banglish times such as "sokal 7ta" and Bengali calendar dates are not read; Bengali calendar dates are asked to be given in the Gregorian calendar. Parts of the day follow the developer's definitions and hour ranges checked against teaching sources; the sources call the boundaries approximate. Printed Panjika time labels (দিবা, রাত্রি) were not found online and are not read. Only the Panjika lookup, typed birth details and birth-time corrections use the reader; the language model receives the original text.

Moon times (P1-ASTRO-001): the Panjika page shows standard rise and set times, which differ from Drik Panchang's by several minutes because Drik times the Moon's centre without refraction. Both are now calculated and shown, labelled. The page truncates times to the minute, so a time can read one minute earlier than Drik Panchang's rounded time. The convention used by printed Bengali Panjikas is not known.
