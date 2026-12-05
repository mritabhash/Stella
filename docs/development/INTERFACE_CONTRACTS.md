# Interface contracts

## Accounts (backend/accounts.py, chat service on port 8100)

No sign-in screen exists yet. This is the contract for building one.

Vite proxies `/api/account` and adds the local service credential. Signed-in calls also send `Authorization: Bearer <token>`. Register, login, reset and renew return `{"token", "expires_at"}`. Tokens expire after 7 days, and renewing replaces the token. A session can be renewed for at most 30 days after sign-in. A 401 means the user must sign in again.

| Request | Body | Result |
|---|---|---|
| POST /api/account/register | invite, username, password (10 to 200 characters) | 201 token; 403 invalid invitation; 409 username taken |
| POST /api/account/login | username, password | token; 401 wrong details; 429 after 5 failures in 15 minutes |
| POST /api/account/reset | code, password | token; every older session ends |
| POST /api/account/renew | none | new token |
| POST /api/account/logout | none; `?everywhere=true` ends all sessions | 204 |
| GET /api/account | none | username, save_history, created |
| PATCH /api/account | save_history | same as GET. Turning history off also stops replies under way from being saved, even if it is turned on again |
| GET /api/account/export | none | account, profiles and conversations |
| POST /api/account/delete | password | 204; removes the account and all its records |
| GET, POST /api/account/profiles | birth profile without an id | list, or 201 profile |
| PUT, DELETE /api/account/profiles/{id} | complete profile for PUT | profile, or 204 |
| GET, POST /api/account/characters/{character}/conversations | title | list (`limit`, `offset`), or 201 conversation |
| GET, DELETE .../conversations/{id} | none | conversation with messages, or 204 |
| DELETE .../conversations/{id}/messages/{message_id} | none | 204; also removes every later message, for edit and regenerate |

`character` is `stella` or `rhea`. Another user's id, another character's conversation and a missing id all return 404. Profile times are returned as HH:MM:SS.

## Chat

`POST /api/characters/stella/chat` accepts three optional fields, which need a session:

- `profile_id` and `comparison_profile_id` load the user's saved profiles. Do not also send the matching inline profile.
- `conversation_id` saves the question and answer. It returns 409 when history is off or the conversation is full. The client still sends recent messages, because the server does not add saved history to the prompt.

A signed-in user can send 20 messages a minute. A stopped reply is saved with `incomplete: true`. Each saved answer includes its `consultation` state, so a conversation can be resumed. Requests without these fields or an Authorization header behave as before.

Response headers: `X-Stella-Activity` and `X-Stella-Consultation` are unchanged. `X-Stella-Passages` lists the knowledge passage ids behind a definition. `resolve_citation(id, character)` in backend/panjika_glossary.py returns the record, or None if that character may not read it.

Validation errors contain type, location and message, without the submitted value. JSON bodies over 3.5 MB return 413.

## Operator settings and commands

- `STELLA_REQUIRE_LOGIN=1` refuses anonymous chat, transcription and place search on port 8100. The default is off for local development.
- `STELLA_ACCOUNTS_DB` changes the database path. The default is .runtime/stella-accounts.sqlite.
- `.venv/Scripts/python.exe scripts/manage_accounts.py invite`, `reset USERNAME`, `backup FILE`, `copy-erasure-record FILE`, or `restore FILE --replace-all-accounts [--without-verified-erasure-record]`. A refused restore prints "Nothing was changed." and exits with 2. While the erasure record is missing or does not match, account endpoints answer 503. Stop the chat service before restoring. Restoring signs everyone out, turns history off and reapplies later deletions from `.runtime/stella-accounts-erased.sqlite`.

## Panjika day: rise and set conventions (P1-ASTRO-001)

`POST /api/characters/stella/panjika/day` keeps `events` unchanged and adds two fields:

- `event_convention`: a sentence describing how `events` are defined (upper limb, standard refraction, civil day).
- `panjika_moon`: `null` when the place has no sunrise that day, otherwise `{moonrise, moonset, day_start, day_end, convention}`. Times are ISO 8601 in the place's time zone, and `moonrise` or `moonset` is `null` when it does not happen inside the Panjika day. The day runs from sunrise to the next sunrise, so a time may carry the next date. The convention is the Moon's centre on the true horizon without refraction, which reproduces Drik Panchang's published times.

The Panjika page shows both, labelled (the developer's decision): the moon cells are marked "standard" and a line below gives the Drik times from `panjika_moon` (src/panjikaMoon.js).

## Credits for GeoNames data (P0-GEO-001, D5)

Place names, coordinates and time zones come from GeoNames, which is licensed under CC BY 4.0. GeoNames asks for credit "with a link or another reference to GeoNames". CC BY 4.0 section 3(a) asks anyone sharing the data to:
- name GeoNames;
- name the licence and give a link to it;
- say whether the data was changed;
- keep the warranty disclaimer.

Section 3(a)(2) allows doing this through a link to a page that carries the information.

**Source of the credit.** `backend/geodata/attribution.json` is the one source. It holds `{id, name, url, text, licence: {name, url}, changes, warranty, used_for}`.
- `GET /api/characters/stella/places` returns it as `attribution` beside `places`. `places` is unchanged.
- Every build writes it at the end of `THIRD_PARTY_NOTICES.txt`, which is served at the site root as `/THIRD_PARTY_NOTICES.txt`.

**What the app must show.** The design owner decides where and how it looks; Claude has not changed any screen. Wherever GeoNames data is shown, a credit must be visible or one link away. The credit names GeoNames and links to `attribution.url`, names the licence and links to `attribution.licence.url`, and includes `changes` and `warranty`. A link to `/THIRD_PARTY_NOTICES.txt`, or to a credits page showing `attribution.text`, `changes` and `warranty`, satisfies the link route.

GeoNames data currently appears in:
- **Birthplace search** (`src/BirthProfileFields.jsx`). The result list shows no credit. After a place is chosen, "GeoNames" appears beside the time zone, without either link.
- **Chat answers that name a city or birthplace** (Panjika and birth charts). These show no credit. The response does not yet say which data it used. Marking such replies, for example with a response header, is an open backend item.
- **A saved profile's place.** The place is shown as the user saved it.

**Not affected.** The GitHub Pages site has no backend, so it shows no GeoNames data. The repository redistributes the unmodified `admin1CodesASCII.txt`; `backend/geodata/README.md` credits GeoNames and links the licence beside it.

The credit text is English only. A Bengali version needs a reviewed translation.
