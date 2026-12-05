# EVALUATION REPORT

December 4 local suite: 34 backend tests passed, including the selected-profile flow and character restriction. Nine frontend unit tests passed including grant scoping. Production Vite build passed. scripts/profile-chat-check.cjs exercised five turns in actual desktop Chromium and checked saved-time preservation. No concurrency, Bengali fluency, physical-device or clinical/predictive validation is implied.
Final regression run after adding compound-request and birthplace-correction cases: 36 backend tests and nine frontend tests passed. Application commit 3cf2ca3. Peak memory and throughput were not measured for this workflow.

## December 5 consultation gate

The six-turn Chromium run selected a saved profile, requested its current Dasha and next boundary, changed the focus to next year, corrected the birth time, continued in Bengali and compared two explicitly shared natal charts. The stored birth time was preserved. The backend compares revisions before accepting continuation state. The additional profile can be selected by name or an explicitly saved relationship. Unknown or ambiguous references trigger clarification. Supported chart calculations can succeed while wedding-date or compatibility conclusions remain unavailable.

The local test suite passed 53 Python tests and 11 JavaScript tests. Fixtures cover interrupted and edited branches, unavailable rules, DST gaps and folds, uncertain birth times, Bengali place aliases, multiple settlements with the same name and ungrounded generated sentences.

The 24-case language benchmark exposed a regression where ordinary conversations were routed to profile clarification. The retained failed run is phase1_final.json. The corrected run is phase1_verified.json, with 24 automated passes, zero transport errors and median total response time 2.346 seconds. Its stricter routing check and citation-excluded script measurement differ from the earlier scoring. A direct score comparison across these rubrics is inappropriate. Reading the responses found awkward Bengali wording and code-switching in grief and personal-address cases. Regional fluency and sensitivity still require independent review. Automated checks exercise specific behaviours and cannot certify all generated claims.

## December 5 Panjika glossary retrieval (P2-RAG-001)

Commit 4381242 on codex/claude-active passed 114 backend tests, 55 of them in backend/tests/test_panjika_glossary.py, and 11 JavaScript tests. The production build completed. The glossary tests use FastAPI's test client against the real chat endpoint with the language model disabled.

Probing the earlier draft found that substring matching answered অতিথি (guest) with Tithi, যোগাযোগ (communication) with Yoga and অনুকরণ (imitation) with Karana. It also gave definitions for “What is yoga exercise?” and “What is the tithi now in Kolkata?”. These are now regression fixtures. Seven deliberate faults in authorization, citation rendering and routing each caused at least one test to fail.

No live browser or live model run was made from this branch. The results cover the listed phrasings and do not establish general retrieval accuracy or Bengali fluency.

## December 5 accounts and city lookup (B01-AUTH-001, P2-RAG-002)

At 3e0692b on claude/authentication, 167 backend tests passed. The 11 JavaScript tests and the production build passed at b0b09ff, and no frontend file changed after that.

Fifteen deliberate faults in ownership, session, consent and deletion checks were tried against the account tests. Two first went unnoticed: a profile update that ignored the owner, and a message deletion that ignored the conversation. The tests were strengthened, and all 15 now cause a failure.

One live run used this worktree's chat service and Vite proxy with a temporary database. Registration, sign-in (1.01 seconds), a saved-profile Dasha answer, its saved history and a backup while running all succeeded. It did not use a browser or the language model. Concurrent load was not measured.

## December 5 knowledge retrieval (K01-LIB-001)

At dcc924e on claude/knowledge-retrieval, 242 backend tests passed. No frontend file changed, so the JavaScript tests and build were not rerun. Nineteen deliberate faults in permission, review-state, matching and routing checks each caused a test to fail.

scripts/evaluate_retrieval.py compared three searches over the 20 passages. The embedding model was paraphrase-multilingual-MiniLM-L12-v2 on the CPU, and its thresholds were chosen on the development questions. All three used the same check for whether a question asks for an explanation. Full output: evaluation/retrieval_results.json.

| Held-out questions (47, of which 31 have an answer) | Concept matching | Embeddings | Concept, then embeddings |
|---|---|---|---|
| Exactly the expected passages | 43 | 24 | 43 |
| Answerable questions with every expected passage | 27 | 11 | 27 |
| Questions given a wrong passage | 2 | 16 | 2 |
| Unrelated questions answered | 0 | 3 | 0 |
| Median search time | 0.4 ms | 15 ms | 0.4 ms |

Without a threshold or that check, embeddings ranked the expected passage first for 15 of the 31 answerable held-out questions and in the top three for 24.

Concept matching scored 42 of 42 on the development questions, but it was tuned on them. The held-out questions were first run at 7b9660d, and the word lists and matcher were not changed afterwards. dcc924e then stopped some questions that want a calculated value from getting a definition, such as “What is Rahul's nakshatra?”. That fault came from a separate probe, and a rerun gave the same retrieval results. Claude wrote the passages, the matcher and both question sets, so real users will probably phrase things in ways these results do not cover. The evaluation measures retrieval only, not the quality of the Bengali text. No live browser or live model run was made.

## December 5 automatic tests (OPS-CI-001)

The commands in .github/workflows/tests.yml were run in order in two fresh clones with new Python and Node installations of the packages. At 99e9b45, 244 Python tests (242 backend, 2 coordination) and 11 JavaScript tests passed and the build completed. At main 4b41def, 61 Python and 11 JavaScript tests passed and the build completed. A deliberate permission fault and a missing import made the backend tests, frontend tests and build steps fail. These were local runs on the development machine. The first GitHub run, at 5f716ec, then passed in 82 seconds with 244 Python and 11 JavaScript tests and a completed build: https://github.com/mritabhash/Stella/actions/runs/47460862115

## December 5 fixes after Astra's review (REVIEW-FIX-001)

Astra reported a consent race and a wrong-city fallback. Both were reproduced before any change. The new regression tests failed on the old code, and 300 Python tests (298 backend, 2 coordination) passed at fc5673d. Fifteen deliberate faults in the new checks were tried. Three first went unnoticed, tests were added, and all 15 now cause a failure. No live browser, live model or GitHub run was made for this commit.

## December 5 fixes after Astra's written reports (REVIEW-FIX-002)

At 4f94d9c, 345 Python tests (343 backend, 2 coordination) passed. Twenty deliberate faults were tried. Three first went unnoticed, tests were added, and all 20 now cause a failure. The passage corrections were checked against the saved copy of the IMD page. The held-out retrieval questions gave the same four misses as before. No live browser, live model or GitHub run was made for this commit.
