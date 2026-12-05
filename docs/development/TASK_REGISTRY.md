# TASK REGISTRY

| ID | Task / files | Dependency | Status | Acceptance and evidence | Limitation |
|---|---|---|---|---|---|
| F01 | Source checkpoint and baseline, Git | Existing workspace | Verified | 32 Python and six JS baseline tests; production build | Source-only checkpoint |
| F02 | Profile grant and branch context, src/consultation.js and main.jsx | F01 | Verified | Three JS permission and branch tests | Local browser identity |
| F03 | Selected-profile Dasha, backend/consultation.py and conversation.py | F02 | Verified | Five browser turns incl. correction and Bengali; two API regression tests | Preset cities and explicit supported phrasing |
| F04 | Typed intent planner and compound handling, backend | F03 | Implemented and tested locally | Scoped corrections, clarification, pair selection, independent computed chart results, and multilingual route regressions | Compatibility and wedding-date rule validation pending |
| F05 | Place lookup and uncertain birth input | F02 | Implemented and tested locally | GeoNames alias and namesake search, unknown and ranged time, DST gaps and folds | Historical geographic boundaries require independent confirmation |
| K01 | Scoped source retrieval and documented rules | F04 | In progress | Versioned library with 20 glossary passages from one source (P2-RAG-001, K01-LIB-001), pending review. Interpretive rules and report reproduction not started | Expert review required |
| P01 | Regional calendar, Muhurta, travel, ceremonies | K01 | Not started | Independent per-tradition fixtures | Source coverage pending |
| M01 | Vision, voice and event completion | F04 | In progress | Real-device interruption and specialist event tests | Partial local smoke coverage |
| B01 | Accounts, storage, operations and capacity | F02 | In progress: accounts, storage and restore implemented and tested under B01-AUTH-001; memory, uploads and monitoring not started; capacity for text chat measured under B01-CAP-001 | Two-account isolation, restoration and 1/3/5/10 concurrent sessions | Loopback development only |
| E01 | Held-out benchmarks and optional training | F04 | Baseline and regression runs recorded | 24 live multilingual prompts and a human review rubric | Native speaker review pending |
| R01 | Commercial and beta release | B01, K01, E01 | Blocked | Licensing clearance and signed-off beta checks | Rights and capacity unresolved |

## First parallel assignments

| Task | Owner | Scope | Acceptance |
|---|---|---|---|
| P1-VERIFY-001 | Astra | Grounding verifier | Conflicting dates, positions and invented citations are withheld in multilingual fixtures |
| P2-RAG-001 | Claude; ready for review at 4381242 on codex/claude-active | Retrieval and source metadata for four glossary passages | Tithi, Nakshatra, Karana and Yoga resolve by citation for Stella and are inaccessible to Rhea or an unknown character. The wording is application-authored. The cited IMD page grants no reuse licence |
| P2-RAG-002 | Claude; awaiting independent verification at 3e0692b on claude/authentication | Daily Panjika for any unambiguous city, and calendar yoga questions | Tokyo and London, Ontario use their own coordinates; namesakes ask for a region; exercise questions stay in ordinary chat |
| K01-LIB-001 | Claude; awaiting independent verification at dcc924e on claude/knowledge-retrieval | Versioned knowledge library, trilingual concept search and retrieval evaluation | Withdrawn, unchecked, restricted and other-character records are never served; a bad collection does not stop the others; held-out results are recorded |
| OPS-CI-001 | Claude; first GitHub run passed; awaiting review at 99e9b45 on claude/continuous-integration | Automatic tests and build on every push | A clean checkout passes, and a deliberate fault fails the run |
| B01-AUTH-001 | Claude; awaiting independent verification at b0b09ff on claude/authentication | Accounts, sessions, saved profiles, opt-in history, backup and restore | Two-account and two-character isolation, consent, expiry, deletion and restore tests pass. See verification/ASTRA_REVIEW_QUEUE.md |
| REVIEW-FIX-001 | Claude; awaiting re-review at fc5673d on claude/review-fixes | Consent race and wrong-city fallback reported by Astra | A turn is never saved after consent was withdrawn during it; a familiar city never replaces another named place in the tested wordings |
| REVIEW-FIX-002 | Claude; awaiting re-review at 4f94d9c on claude/review-fixes-2 | Defects in Astra's restore review and passage audit | A restore keeps later deletions, consent withdrawals and password resets; corrected passages match the source |
| B01-CAP-001 | Claude; awaiting review at 636e535 on claude/capacity | Simultaneous users and long conversations | 1, 3, 5 and 10 synthetic users answered with private histories; long Bengali conversations no longer fail |
| R01-LIC-001 | Claude; awaiting review on claude/licences | Licence register for the beta | Every package, model, dataset and asset in use has a recorded licence and source; the decisions only the developer can make are listed in LICENSE_REGISTER.md |
| B01-CAP-002 | Claude; awaiting review on claude/media-capacity | Pictures and voice under load | 1, 3, 5 and 10 synthetic users send pictures and voice clips; results and failures recorded |
| B01-VOICE-001 | Claude; awaiting review on claude/voice-queue | Keep the speech model loaded and queue recordings | Recordings that arrive together are all transcribed, in order, by one loaded model; a stopped, stuck or abandoned transcription never answers another recording |
| B01-IMG-001 | Claude; awaiting review on claude/image-allowance | Room a picture takes in the model | The trimming allowance covers every measured picture; a picture after a long Bengali conversation is answered |
| B01-IMG-002 | Claude; awaiting review on claude/photo-resize | Shrink large photos in the browser | Phone photos are accepted; a photo that fits is sent unchanged; a shrunk photo is no smaller than what the model sees and keeps its orientation |
| REVIEW-FIX-003 | Claude; awaiting re-review on claude/erasure-record | Erasure record loss reported by Astra under AR-002 | A lost, replaced or older erasure record is never silently recreated; restore refuses it unless the disaster procedure is chosen |
| P0-GEO-001 | Claude; awaiting review on claude/p0-geonames-credits | GeoNames attribution text and frontend credits contract (D5) | One credit source, returned with place results and written into the notices; the screen contract is set out for the design owner |
| P0-ART-001 | Claude; awaiting review on claude/p0-artwork-rights | Artwork rights register (D4) | Every shipped image is recorded with hash, origin, credentials and use; the rights decisions are listed for the developer |
| P1-ASTRO-001 | Claude; awaiting review on claude/p1-astronomy-accuracy | Moonrise and moonset difference reported by Astra | The cause is identified and tested against independent references; no fixed offset is applied |
| P1-NUM-001 | Claude; awaiting review on claude/p1-bengali-numerals | Bengali numerals and written dates and times | Panjika, typed birth details and birth-time corrections accept Bengali numerals and written dates and times; unclear ones are asked about, never guessed |
| R01-LIC-003 | Claude; awaiting review on claude/p0-licence-corrections | Astra's licence findings (AR-009, AR-014), notices and a release build | Every build lists its third-party code with licence texts; a release build carries no palm model; the public site's contents are recorded |
| R01-LIC-002 | Claude; awaiting review on claude/font-licences | Licences of the six web fonts | Each family's licence is read from its source and recorded |
| B01-UI-001 | Astra | Sign-in, history consent and account screens | Uses the contract in INTERFACE_CONTRACTS.md; the browser stops being the only store for profiles |
| B01-MEM-001 | Unassigned; start after B01-AUTH-001 is reviewed | Long-term memory notes | User-approved notes can be listed, corrected, deleted and disabled, and never cross users or characters |
| P1-LANG-001 | Luna | Evaluation fixtures | New held-out Bengali and Banglish cases, independent human scores tracked separately |
| P1-PLACE-001 | Local implementation complete | Direct conversational birthplace | Tokyo, Cambridge disambiguation and invalid qualifier tests pass |
| INTL-001 | Unassigned | Independent international astrologers | Separate language, methods, tool permissions, voice and memory per character |
| MOBILE-001 | Unassigned | Android and iOS readiness | Physical-device keyboard, microphone permissions, uploads, reduced motion and safe-area checks |
