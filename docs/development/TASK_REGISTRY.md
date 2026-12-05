# TASK REGISTRY

| ID | Task / files | Dependency | Status | Acceptance and evidence | Limitation |
|---|---|---|---|---|---|
| F01 | Source checkpoint and baseline, Git | Existing workspace | Verified | 32 Python and six JS baseline tests; production build | Source-only checkpoint |
| F02 | Profile grant and branch context, src/consultation.js and main.jsx | F01 | Verified | Three JS permission and branch tests | Local browser identity |
| F03 | Selected-profile Dasha, backend/consultation.py and conversation.py | F02 | Verified | Five browser turns incl. correction and Bengali; two API regression tests | Preset cities and explicit supported phrasing |
| F04 | Typed intent planner and compound handling, backend | F03 | Implemented and tested locally | Scoped corrections, clarification, pair selection, independent computed chart results, and multilingual route regressions | Compatibility and wedding-date rule validation pending |
| F05 | Place lookup and uncertain birth input | F02 | Implemented and tested locally | GeoNames alias and namesake search, unknown and ranged time, DST gaps and folds | Historical geographic boundaries require independent confirmation |
| K01 | Scoped source retrieval and documented rules | F04 | In progress | Four glossary passages implemented under P2-RAG-001, pending review. Interpretive rules and report reproduction not started | Expert review required |
| P01 | Regional calendar, Muhurta, travel, ceremonies | K01 | Not started | Independent per-tradition fixtures | Source coverage pending |
| M01 | Vision, voice and event completion | F04 | In progress | Real-device interruption and specialist event tests | Partial local smoke coverage |
| B01 | Accounts, storage, operations and capacity | F02 | Not started | Two-account isolation, restoration and 1/3/5/10 concurrent sessions | Loopback development only |
| E01 | Held-out benchmarks and optional training | F04 | Baseline and regression runs recorded | 24 live multilingual prompts and a human review rubric | Native speaker review pending |
| R01 | Commercial and beta release | B01, K01, E01 | Blocked | Licensing clearance and signed-off beta checks | Rights and capacity unresolved |

## First parallel assignments

| Task | Owner | Scope | Acceptance |
|---|---|---|---|
| P1-VERIFY-001 | Astra | Grounding verifier | Conflicting dates, positions and invented citations are withheld in multilingual fixtures |
| P2-RAG-001 | Claude; ready for review at 4381238 on codex/claude-active | Retrieval and source metadata for four glossary passages | Tithi, Nakshatra, Karana and Yoga resolve by citation for Stella and are inaccessible to Rhea or an unknown character. The wording is application-authored. The cited IMD page grants no reuse licence |
| P2-RAG-002 | Unassigned; start after P2-RAG-001 is reviewed | Undated and unsupported-city Panjika questions | “What is the yoga now in Kolkata?” and “What is the tithi in Tokyo?” ask for calculation inputs instead of reaching the language model or a definition. Yoga exercise questions still reach ordinary chat |
| P1-LANG-001 | Luna | Evaluation fixtures | New held-out Bengali and Banglish cases, independent human scores tracked separately |
| P1-PLACE-001 | Local implementation complete | Direct conversational birthplace | Tokyo, Cambridge disambiguation and invalid qualifier tests pass |
| INTL-001 | Unassigned | Independent international astrologers | Separate language, methods, tool permissions, voice and memory per character |
| MOBILE-001 | Unassigned | Android and iOS readiness | Physical-device keyboard, microphone permissions, uploads, reduced motion and safe-area checks |
