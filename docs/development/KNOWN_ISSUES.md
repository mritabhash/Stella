# KNOWN ISSUES

Some unsupported questions still reach free-form inference. Four city presets, limited Banglish variants and exact recorded birth times constrain profile consultations. Historical location ambiguity and method validation require broader coverage. Existing FastAPI test client emits one deprecation warning.

Accounts (B01-AUTH-001, not independently reviewed):

- No sign-in screen exists. Anonymous chat stays available unless STELLA_REQUIRE_LOGIN=1 is set.
- The calculation service on port 8001 does not check user sessions. It stores no user data.
- Someone who knows a username can block its sign-in for 15 minutes with five wrong passwords.
- The chat limit is counted in one process and resets when that process restarts.
- The database and its backups are not encrypted. Protect them with Windows account permissions and disk encryption.
- Restoring an old backup brings back accounts and conversations deleted after it was made.
- If a browser stores the bearer token, a script injection bug could expose it. Decide where to keep it when the sign-in screen is built.

Daily Panjika: cities outside Kolkata, Dhaka, London and Sydney must be written in English after "in", "for" or "at", with a capital letter. "Now" asks for a date, because the daily result describes sunrise rather than the current moment.

Knowledge library (K01-LIB-001, not independently reviewed):

- All 20 passages cite one page. No subject expert or native Bengali speaker has reviewed them.
- Questions that describe a concept without naming it can miss, such as “Why do sidereal and tropical positions differ?”. A question about a tithi after midnight gets the general tithi definition.
- A definition question that names a city is treated as a calculation and asks for a date.
- Sources record a region and a tradition, but retrieval does not filter by them. Add this before a second tradition is loaded.
- নক্ষত্র also means star in ordinary Bengali and always returns the Panjika meaning.
