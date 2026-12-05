# Astra review queue

Astra has begun reviewing. Her first findings are fixed under AR-006 and her written reports under AR-007. No item has been approved yet. Claude wrote the code and the tests. The commits are stacked, so review and merge them in this order. Full backend suite: 167 passed at 3e0692b, 242 at dcc924e, 298 at fc5673d, 343 at 4f94d9c, 376 at a69967a and 387 on claude/erasure-record, with 19 JavaScript tests.

## AR-001: Glossary retrieval

- Task, branch, commit: P2-RAG-001, codex/claude-active, 4381242
- Priority: medium
- Subsystem and files: knowledge retrieval; backend/panjika_glossary.py, backend/conversation.py, backend/planner.py
- Implemented: four character-scoped passages, with citations rendered from the retrieved record
- Decision: keep records in code while there are four; no database or embedding model
- Reason for review: adds the X-Stella-Passages header and changes planner matching
- Tests: 114 backend tests passed at this commit
- Limitations: no expert or native Bengali review; the cited page grants no reuse licence
- Verify: try more Bengali compounds and dated phrasings against `retrieve`
- Next action: review the diff and merge codex/claude-active

## AR-002: Accounts, ownership and history

- Task, branch, commit: B01-AUTH-001, claude/authentication, b0b09ff
- Priority: high
- Subsystem and files: authentication and private storage; backend/accounts.py, backend/store.py, backend/body_limit.py, backend/conversation.py, scripts/manage_accounts.py
- Implemented: invitations, sessions, saved profiles, opt-in history, export, deletion, limits, backup and restore
- Decision: see "Accounts and private storage" in DECISION_LOG.md
- Reason for review: this is the privacy boundary between users
- Assumptions: one chat service process; loopback only; an operator passes codes to testers privately
- Tests: 33 account tests passed; each of 15 deliberately broken guards failed a test; one live run passed through this worktree's Vite proxy
- Limitations: listed under accounts in KNOWN_ISSUES.md
- Verify: attack ownership with two accounts; check session handling, consent changes during streaming, and the restore procedure
- Next action: security review before any tester receives an invitation

## AR-003: Daily Panjika for any city

- Task, branch, commit: P2-RAG-002, claude/authentication, 3e0692b
- Priority: high
- Subsystem and files: calculation inputs; backend/conversation.py (`panjika_places`), backend/places.py, backend/planner.py
- Implemented: unambiguous cities use their own coordinates and time zone; calendar yoga questions reach the engine
- Decision: never choose between namesakes by population
- Reason for review: it decides which coordinates a calculation uses
- Assumptions: a bare "London" still means the London, England preset
- Tests: 20 added cases; planner output is identical to main for every string in phase1_cases.json
- Limitations: cities outside the four presets must be written in English after "in", "for" or "at", with a capital letter
- Verify: compare several results with an independent Panchang; try misleading place names
- Next action: review with AR-002

## AR-004: Knowledge library

- Task, branch, commit: K01-LIB-001, claude/knowledge-retrieval, 7b9660d and dcc924e
- Priority: medium
- Subsystem and files: knowledge retrieval; backend/knowledge/, backend/panjika_glossary.py, backend/conversation.py (`definition_response`), scripts/evaluate_retrieval.py
- Implemented: versioned sources and passages, 16 new passages, search in three languages, retrieval evaluation
- Decision: see "Knowledge library and search" in DECISION_LOG.md
- Reason for review: it decides what each character may read, and 16 factual summaries are new
- Assumptions: the IMD explanation page is an acceptable reference for general Panchang terms
- Tests: 242 backend tests passed; each of 19 deliberately broken guards failed a test
- Limitations: listed under the knowledge library in KNOWN_ISSUES.md
- Verify: compare every new passage with the cited page; write fresh questions without looking at the word lists; check that definitions answered before the planner never displace a calculation
- Next action: factual review of the passages, then merge after AR-003

## AR-005: Automatic tests

- Task, branch, commit: OPS-CI-001, claude/continuous-integration, 99e9b45
- Priority: medium
- Subsystem and files: .github/workflows/tests.yml
- Implemented: tests and build on every push, with read-only repository access, no secrets and actions pinned to exact commits
- Decision: one Windows job, matching the development machine; standard runners are free for this public repository
- Reason for review: it runs on every agent's branch that contains the file
- Tests: the same commands passed in clean clones of this branch and main; deliberate faults failed
- Limitations: listed under automatic tests in KNOWN_ISSUES.md
- Verify: read the first GitHub run, which passed: https://github.com/mritabhash/Stella/actions/runs/47460862115
- Next action: decide how the palm reader's code should enter the repository. Its upstream is recorded as MIT, but no licence file is in this worktree's copy

## AR-006: Fixes for Astra's first findings

- Task, branch, commit: REVIEW-FIX-001, claude/review-fixes, fc5673d
- Priority: high. Review it together with AR-002 and AR-003, which it corrects
- Subsystem and files: backend/accounts.py, backend/store.py, backend/places.py, backend/conversation.py, backend/chart_chat.py, backend/consultation.py
- Consent race: turning history off and on again during a reply saved that turn. Each withdrawal is now counted, and a turn is saved only if the count is the same as when its request began
- Wrong city: “in London Ontario”, “New London” and “in tokyo, not kolkata” used a preset city, and “in Tokyo and Paris” dropped Paris. “Birth chart … in London, Ontario” used London, England. A city is now used only when the nearest words on each side are ordinary question words; otherwise Stella asks
- Tests: 300 Python tests passed; the new cases failed before the fix; each of 15 deliberately broken guards failed a test
- Limitations: listed under city wording in KNOWN_ISSUES.md
- Verify: try new place wordings in all three languages; change consent repeatedly during a live streamed reply
- Still open: the account restore drill, an independent Panchang comparison, and a passage-by-passage factual review
- Check in the restore drill: restoring a backup also restores the consent setting it contains, so history can be on again for someone who turned it off after the backup. Decide whether a restore should turn history off for everyone

## AR-007: Fixes for Astra's restore review and passage audit

- Task, branch, commit: REVIEW-FIX-002, claude/review-fixes-2, 4f94d9c
- Priority: high
- Subsystem and files: backend/store.py, backend/accounts.py, scripts/manage_accounts.py, backend/knowledge/panjika-glossary.json, backend/panjika_glossary.py, backend/planner.py
- Consent: a restore turns history off for everyone
- Deletions: deleting an account, profile, conversation or message also records its id in a separate file, in the same transaction. A restore deletes those records again. Message ids are never reused
- Passwords: if a password was reset after the backup, the old one does not work after a restore. The account needs a new reset code
- Schema: a backup must match its version's schema exactly. The new database is prepared and checked in a separate file, then swapped in. The replaced database is kept, and the command prints its path
- Message limit: checked again when a turn is saved. A turn over the limit is not saved, and the reply itself is unaffected
- Passages: the Central Station is named in day-from-sunrise and moon-age, and Indian Standard Time in ahargana, in both languages. same-instant says that almanacs may calculate differently
- Routing: a named day, such as “the Christmas Eve tithi”, asks for a date and city. Astra's Bengali question about a tithi ending before sunrise finds its passage
- Tests: 345 Python tests passed; each of 20 deliberately broken guards failed a test. The operator commands were also tested in separate processes
- Limitations: listed under restoring accounts in KNOWN_ISSUES.md
- Verify: rerun the restore drill; check the new Bengali sentences; decide whether the erasure record is durable enough for the beta
- scripts/review_restore_drill.py expects the deleted conversation to return, so it will now fail at that check

## AR-008: Long conversations and simultaneous users

- Task, branch, commit: B01-CAP-001, claude/capacity, 1e2e5da and 636e535
- Priority: medium
- Subsystem and files: backend/chat_quality.py (`fit_history`), backend/conversation.py, scripts/start_ai_services.ps1, scripts/measure_capacity.py
- Implemented: long conversations are trimmed to fit the model; a refused message gets the existing “too long” message instead of “unavailable”; the model writes two replies at once; a repeatable capacity measurement
- Decision: see "Two replies at once" in DECISION_LOG.md
- Reason for review: it changes what the model sees and how the model server starts. Luna maintains the start script
- Tests: 355 Python tests passed; each of 7 deliberately broken checks failed a test; results in EVALUATION_REPORT.md
- Note: 1e2e5da was committed with two failing tests, corrected in 636e535. Review them together
- Limitations: listed under long conversations in KNOWN_ISSUES.md
- Verify: send an image in a long conversation; restart services with the new start script and check GPU memory
- Next action: review. Pictures and voice were measured afterwards under AR-010

## AR-009: Licence register

- Task, branch: R01-LIC-001, claude/licences
- Priority: medium, but it blocks a public beta
- Files: docs/development/LICENSE_REGISTER.md only. No code changed
- Implemented: licences of 28 app packages, 131 AI-environment packages, 187 npm packages, the model weights, runtimes and datasets, each with where it was read
- Needs the developer: D1 to D5 in the register. D1, choosing the AGPL or the Swiss Ephemeris Professional Licence, is the main one. D2, the palm model's training photos, is the next
- Verify: rerun the two commands at the end of the register; check the Swiss Ephemeris and GeoNames terms against their own sites; check the Google Fonts licences, which were not checked
- Next action: the developer decides D1 to D5

## AR-010: Pictures and voice under load

- Task, branch: B01-CAP-002, claude/media-capacity
- Priority: medium
- Files: scripts/measure_capacity.py (image, voice and media workloads), backend/tests/test_capacity_script.py, evaluation/capacity_media.json
- Found: pictures hold up at 10 users. Voice does not: one recording at a time, others refused and lost, each taking about 6.5 seconds because the speech model reloads every time
- Tests: 359 Python tests passed. The new tests check that the synthetic picture passes the chat's picture validation and reaches the model
- Verify: rerun with the command in the script's docstring and `--workloads image voice media`; check the voice finding in the app with two browser tabs
- Next action: review. The voice problem it found is fixed under AR-011

## AR-011: Voice queue

- Task, branch: B01-VOICE-001, claude/voice-queue, stacked on claude/media-capacity
- Priority: medium. It changes the transcribe endpoint's behaviour, which Luna's voice pipeline and the app use
- Files: backend/speech.py (new), backend/conversation.py (transcribe endpoint), scripts/transcribe_clip.py (`--serve` mode; the one-shot mode still works), backend/tests/test_speech.py
- Behaviour: recordings wait their turn instead of being refused. Up to six are held, then 429 as before. A worker that stops is restarted (503 for that recording); one that takes over 120 seconds is replaced (504). An unreadable recording still gives 422
- Safety: each recording carries a number, and a reply with the wrong number is discarded and the worker restarted. A recording whose request is abandoned also restarts the worker, so its transcript can never reach someone else
- Tests: 372 Python tests passed. Each of 5 deliberately broken guards failed a test. The real worker was also run by hand with the synthesised clip
- Verify: two browser tabs recording at once should both get transcripts; rerun the measurement with `--workloads voice media`
- Next action: decide whether to install cuBLAS for transcription on the GPU, and whether the app should say a recording is waiting

## AR-012: Room a picture takes

- Task, branch: B01-IMG-001, claude/image-allowance, stacked on claude/voice-queue
- Priority: low. No behaviour changed
- Files: scripts/measure_image_tokens.py (new), evaluation/image_tokens.json, two tests in backend/tests/test_chat_quality.py
- Found: the largest picture takes 1,026 tokens, under the 1,100 allowed. Most phone photos never reach Stella because the app refuses files over 2 MB, and a 4032 × 3024 photo is over the service's 12-million-pixel limit
- Tests: 376 Python tests passed. Setting the allowance to 900 failed two tests
- Verify: rerun the script under a GPU reservation; send a real phone photo in the app
- Next action: review. Photos are now shrunk in the browser under AR-013

## AR-013: Photos shrunk in the browser

- Task, branch: B01-IMG-002, claude/photo-resize, stacked on claude/image-allowance
- Priority: medium. It changes what the app sends with a picture, and the palm reader now receives the shrunk photo
- Files: src/photo.js (new), src/photo.test.js (new), `prepareImage` in src/main.jsx, package.json (test list)
- Behaviour: photos up to 20 MB are accepted. One that already fits is sent byte for byte; a larger one is shrunk to fit 1024 × 1024 and saved losslessly, or as JPEG at quality 95 if that is too large. The refusal messages now say 20 MB and give the reason
- Tests: 19 JavaScript tests and the build passed. Each of 6 deliberately broken rules failed a test. Checked in Chrome with drawn photos, a rotated photo and the attach button
- Verify: attach a real phone photo on Safari and an Android phone; check that the palm reader still finds lines on a shrunk photo
- Next action: review the interface wording with the design owner

## AR-014: Font licences

- Task, branch: R01-LIC-002, claude/font-licences, stacked on claude/photo-resize
- Priority: low. Documentation only
- Files: docs/development/LICENSE_REGISTER.md (D3 and a new Fonts table)
- Found: all six families are under the SIL Open Font License 1.1 and none reserves its name, so self-hosting is allowed. The privacy question of loading them from Google remains a decision
- Verify: compare the table with each family's page on fonts.google.com
- Next action: the developer decides whether to keep loading fonts from Google

## AR-015: Erasure record loss (re-review of AR-002)

- Task, branch: REVIEW-FIX-003, claude/erasure-record, stacked on claude/font-licences
- Priority: high. Privacy: deleted records must not return after a restore
- Finding: Astra's restore review showed that deleting or replacing `.runtime/stella-accounts-erased.sqlite` let the service create an empty record, after which a restore brought deleted people back
- Files: backend/store.py (schema version 3, `erasure_link`), backend/accounts.py, backend/conversation.py (503 handler), scripts/manage_accounts.py, backend/tests/test_accounts.py
- Behaviour: the record carries an identity and a change count; the accounts database stores the same pair, and both are counted in one transaction. Opening refuses a missing, blank, foreign or older record, and account endpoints answer 503. A restore checks the backup and record before anything is replaced, and refuses a backup of other accounts or newer than the record. `copy-erasure-record` makes a checked copy. `--without-verified-erasure-record` is the disaster procedure: every password is withdrawn and a warning says deleted records may return. A database from before this change adopts a present record, never a missing one
- Tests: 64 account tests, 387 backend and 19 JavaScript passed. Each of 10 deliberately broken guards failed a test, after three tests were tightened so that the identity and both backup checks are each needed
- Limitations: the disaster procedure cannot know what was deleted after the backup; records deleted before 4f94d9c can return; the record and its copies are not encrypted
- Verify: rerun your loss drill (delete, empty, replace with another installation's record, put back an older copy), then a restore in both modes
- Next action: re-review AR-002 with this change

## AR-016: Licence corrections and a release build without the palm reader

- Task, branch: R01-LIC-003, claude/p0-licence-corrections, stacked on claude/erasure-record (see BRANCH_DEPENDENCIES.md for why)
- Priority: critical. Public distribution and licensing. Addresses the AR-009 and AR-014 findings, which stay open until you re-review them
- Files: docs/development/LICENSE_REGISTER.md, scripts/third-party-notices.mjs and its test, licenses/, vite.config.js, src/main.jsx (one guard on the palm path), package.json, .github/workflows/tests.yml, docs/development/BRANCH_DEPENDENCIES.md (new)
- Behaviour: every build ships THIRD_PARTY_NOTICES.txt generated from the bundle. `npm run build:release` drops the palm model, ONNX Runtime and the palm code, and the palm option attaches the photo without lines with a short message. CI runs the release build from a clean checkout
- Register: pyswisseph listed apart from the Swiss Ephemeris library (it is AGPL-3.0 only; D1 split into D1a and D1b); Inter now links rsms/inter; a distribution inventory, including the GitHub Pages site, which serves the palm model (hash identical to ours), ONNX Runtime and 61 artwork files. No secrets, source maps or personal records were found there; nothing on the site was changed
- Tests: 387 backend, 22 JavaScript; both builds checked: the release build has no onnx, ort or palm file and no notice warning
- Limitations: onnxruntime-web's licence text is not yet kept (its repository answered 404), so the default build warns; artwork remains in both builds pending D4; the legal reading of D1b needs a lawyer
- Verify: compare THIRD_PARTY_NOTICES.txt from `npm run build` with the bundle; check the D1b reading against pyswisseph's sources
- Next action: the developer decides D1 to D5 and whether the Pages site should keep serving the palm model and artwork

## AR-017: Bengali numerals, written dates and times

- Task, branch: P1-NUM-001, claude/p1-bengali-numerals, stacked on claude/p0-licence-corrections
- Priority: high. It decides which date and time a calculation uses. Addresses your finding that Bengali-numeral ISO dates failed (PANCHANG_COMPARISON, still uncommitted in stella-review)
- Files: backend/dates.py (new), backend/conversation.py (`daily_reply`), backend/chart_chat.py (`birth_reply`), backend/consultation.py (`consult`), backend/planner.py (a time in words counts as a time correction), backend/tests/test_dates.py and test_bengali_numerals.py (new)
- Behaviour: dates such as ২০২৬-১২-০৫, ৫ই ডিসেম্বর ২০২৬, ১৯৯৯ সালের ১৩ অক্টোবর, ১৩-১০-১৯৯৯ and December 5, 2026, and times such as সকাল ৭টা ৩০ মিনিট, রাত ১১টা, সাড়ে ৭টা and সন্ধ্যা ৬:৪৫, are read in a parsing copy only. Saved text, names and the model's input are unchanged. Asked about instead of guessed: 05/12/2026 (either order), ৭টা with no সকাল or রাত, Bengali calendar dates (বৈশাখ ...), and impossible dates or times
- Decisions: parts of the day as the developer defined them: প্রভাত and ভোর dawn (3–6), সকাল morning (4–11), দুপুর late morning (11 am to 3 pm), বিকেল afternoon (2–6 pm), সন্ধ্যা evening (5–9 pm), রাত night (7 pm to 4 am). The hour ranges were compared with UT Austin's Telling Time in Bangla, Omniglot and the Basic Bangla course, which give them as approximate, and the developer confirmed them. Any other hour with a part of the day, such as দুপুর ১০টা, is asked about
- Date link: Bengali counts the night with the day before it. "২ ডিসেম্বর দিবাগত রাত ২টা" becomes 3 December 02:00. "২ ডিসেম্বর রাত ২টা" without দিবাগত is asked about, as is a night time after midnight in a reply to a question that already has the date. A correction to a profile's birth time at night after midnight explains how to change the profile's date instead. Drik Panchang's Bengali Panjika likewise runs its day from sunrise and labels times after midnight with the next date
- Tests: 81 new; 468 backend and 22 JavaScript passed. Each of 14 deliberately broken guards failed a test. Kolkata 2026-12-05 written as ৫ ডিসেম্বর ২০২৬ gives Krishna Dvadashi, Chitra, Saubhagya, Kaulava, as in your Drik comparison
- Limitations: two-digit years, Banglish times (sokal 7ta), Bengali calendar conversion and Muhurta date ranges are not handled. English "7 pm" without minutes is unchanged from before
- Verify: try more spellings and regional forms; check the night and noon conventions with a native speaker
- Next action: review with AR-003

## AR-018: Moonrise and moonset difference

- Task, branch: P1-ASTRO-001, claude/p1-astronomy-accuracy, stacked on claude/p1-bengali-numerals
- Priority: high. Calculation accuracy. Answers your PANCHANG_COMPARISON finding
- Report: docs/development/verification/MOON_RISE_SET_VALIDATION.md
- Finding: no defect. Stella uses the standard convention (upper limb, refraction, civil day) and agrees with the US Naval Observatory within 34 s outside the Arctic in 120 cases from 1905 to 2100. Drik publishes the Moon's centre on the true horizon without refraction, within the Panjika day; that reproduces all six Drik times checked (London, Kolkata, Tokyo) within 23 s and explains Tokyo's missing moonrise
- Change: the Panjika day response adds `event_convention` and `panjika_moon` (INTERFACE_CONTRACTS.md). `events` and the app are unchanged. No offset is added anywhere
- Files: backend/engine.py, backend/tests/test_moon_rise_set.py (new, 126 tests), scripts/fetch_usno_moon.py (new), docs/development/evaluation/moon_rise_set_usno.json and moon_rise_set_drik.json (new)
- Tests: 594 backend passed. Breaking each of four convention choices made tests fail
- Limitations: the convention of printed Bengali Panjikas is unknown; six Drik cases only; elevation not modelled
- Verify: check the altitude reasoning in the report; compare more Drik days, ideally a printed Panjika
- Display, second commit: the developer chose "Both labelled". The Panjika page marks the moon cells "standard" and adds a line with the Drik times (src/panjikaMoon.js, 3 tests in src/panjikaMoon.test.js); the method notes describe both conventions. Existing classes only. Checked in the browser for Kolkata 2026-12-05. npm test 25 passed; build passed; 594 Python tests passed
- Next action: the design owner may review the wording and placement of the moon line

## AR-019: Artwork rights register

- Task, branch: P0-ART-001, claude/p0-artwork-rights, stacked on claude/p1-astronomy-accuracy
- Priority: Priority Zero item D4. Licensing; no code path of the app changes
- Report: docs/development/ARTWORK_REGISTER.md; per-file record docs/development/ARTWORK_REGISTER.json (61 images)
- Finding: the 29 PNGs carry C2PA manifests naming ChatGPT gpt-image, OpenAI Media Service API, certificates issued to OpenAI OpCo, LLC, created 2026-12-02 to 2026-12-03. The 32 chibi WebP sprites carry no metadata; their source sheet (SHA-256 83d3bdb6…) is not in the repository, and the PNG sheet in the prototype workspace is a different file with no metadata. The build and the Pages site serve exactly the registered 61 files. `rhea-face-v2.png` is published but unused; 16 images are used only by the art library page
- Change: scripts/artwork_register.py (new: --write, --check), backend/tests/test_artwork_register.py (new, 4 tests on synthetic images; each of four guards broken in turn made a test fail)
- Tests: 598 Python tests passed
- Limitations: C2PA signatures are read, not verified; usage is found by text search; CI cannot run --check because public/ is untracked
- Verify: run the script yourself; check the C2PA reading against a validator such as c2patool if available
- Next action: the developer decides D4a to D4d

## AR-020: GeoNames credits

- Task, branch: P0-GEO-001, claude/p0-geonames-credits, stacked on claude/p0-artwork-rights
- Priority: Priority Zero item D5. Licensing; shared interface (place search response)
- Change: backend/geodata/attribution.json (new) holds the credit, licence, changes and warranty. `GET /api/characters/stella/places` adds `attribution` and leaves `places` unchanged. scripts/third-party-notices.mjs writes the credit into THIRD_PARTY_NOTICES.txt. INTERFACE_CONTRACTS.md gains "Credits for GeoNames data"
- Sources: https://www.geonames.org/export/ ("give credit to GeoNames ... with a link or another reference"); CC BY 4.0 legal code, section 3(a), read on 2026-12-05
- Tests: one new endpoint test and one new notices test; npm test 26 passed; release build passed; 599 Python tests passed
- Limitations: no screen shows the full credit yet (design owner); chat answers that use GeoNames places do not mark it; the credit is English only
- Verify: that the `changes` sentence is accurate against backend/places.py `database()`
- Next action: the design owner places the credit; the backend can then mark chat answers that use GeoNames
