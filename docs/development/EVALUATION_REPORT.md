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

## December 5 simultaneous users (B01-CAP-001)

scripts/measure_capacity.py started its own model and chat services on loopback with a temporary account database. Synthetic users signed in, saved a profile, turned history on and asked four questions each. Each user asked again as soon as an answer ended, which is harsher than real use. The model was Qwen3-VL-4B Q4_K_M through llama.cpp b12939 (Vulkan) on the RTX 5060, writing two replies at once. Results at 636e535 are in evaluation/capacity_2_slots.json.

| Users at once | Calculations and definitions, slowest 5% complete | Conversation, median time to first text | Long answers in a long conversation, median time to first text | Long answers, slowest 5% complete |
|---|---|---|---|---|
| 1 | 0.08 s | 0.42 s | 0.42 s | 3.6 s |
| 3 | 0.10 s | 0.77 s | 0.67 s | 8.2 s |
| 5 | 0.13 s | 1.9 s | 5.0 s | 9.4 s |
| 10 | 0.22 s | 4.0 s | 10.7 s | 18.1 s |

All 272 requests were answered, and every saved history held exactly its own user's questions. Peak GPU memory was 6.4 GiB of 8 GiB, including other programs on the machine.

Before the change, the model wrote one reply at a time. At 10 users, the median time to first text for long answers was 18.8 seconds, against 10.5 with two at once and 7.4 with four. Four slots used 7.6 GiB, too close to the card's limit with other programs running. See evaluation/capacity_slot_comparison.json.

A Bengali conversation needs about five times as many model tokens per character as an English one. Before the fix, Bengali conversations above about 8,000 characters failed with “Stella's local model is unavailable” on every later turn. With the oldest turns left out, conversations of seven messages of up to 2,390 characters each were answered. The estimate was compared with the model's own token count for English, Bengali, Banglish, Bengali numerals and emoji.

Images and voice were measured afterwards. See the next section.

Not measured: images, voice transcription, Rhea, the calculation service on port 8001, real network conditions and hours-long use. The model's reply quality under load was not reviewed.

## December 5 pictures and voice under load (B01-CAP-002)

The same script, extended, ran three rounds for each of 1, 3, 5 and 10 users with the model writing two replies at once. Pictures were a 900 × 600 drawing made by the script. Voice clips were a 6-second English sentence spoken by the Windows speech synthesiser. No real person's image or voice was used. The services ran from the working tree at 9647839 plus the uncommitted script changes committed with this report. Results are in evaluation/capacity_media.json.

| Users at once | Picture questions, median complete | Pictures, slowest 5% complete | Voice clips transcribed | Voice clips refused as busy | Transcription time |
|---|---|---|---|---|---|
| 1 | 1.6 s | 9.2 s (the first picture) | 3 of 3 | 0 | 6.6 s |
| 3 | 0.9 s | 3.7 s | 3 of 9 | 6 | 6.6 s |
| 5 | 2.4 s | 3.9 s | 3 of 15 | 12 | 6.6 s |
| 10 | 4.7 s | 7.0 s | 3 of 30 | 27 | 6.5 s |

- **Pictures:** all 57 picture questions were answered, and every history held exactly its own user's questions. Peak GPU memory was 6.3 GiB, including other programs, about the same as text alone. The first picture after start took 9 seconds.
- **Voice:** only one clip is transcribed at a time, and any clip that arrives meanwhile is refused at once with HTTP 429. The app shows that refusal as "Local transcription unavailable", and the recording is lost. Every clip starts a new process that loads the speech model on the CPU. About 9 clips a minute can be transcribed, whatever the number of users. Each transcript heard 13 of the 14 spoken words; "tithi" came back as "tithy".
- **Mixed:** with 10 users sending text, pictures and voice together, calculations stayed under 0.3 s and conversation and pictures under 5.6 s. 1 of 6 voice clips was transcribed.

Not measured: real photographs, pictures late in a long conversation, Bengali speech, recordings longer than 6 seconds and voice output.

## December 5 voice queue (B01-VOICE-001)

The speech model now stays loaded in one worker process, and recordings that arrive while it is busy wait their turn. Up to six are held; more are refused with 429. The same measurement was repeated with the services running 5aa55f7 plus the uncommitted queue, which is committed with this report. Results are in evaluation/capacity_voice_queue.json.

| Users sending voice at once | Transcribed before | Transcribed now | Median time now |
|---|---|---|---|
| 1 | 3 of 3, 6.6 s | 3 of 3 | 4.2 s |
| 3 | 3 of 9 | 9 of 9 | 12.7 s |
| 5 | 3 of 15 | 15 of 15 | 21.1 s |
| 10 | 3 of 30 | 18 of 30, 12 refused as the queue was full | 25.2 s |

- With 10 users mixing text, pictures and voice, all 6 recordings were transcribed, against 1 before. The median was 12.9 s. Calculations stayed under 0.4 s and pictures under 7.3 s.
- Transcription itself takes about 4.2 seconds for a 6-second clip on the CPU. Loading the model took only about 2.6 seconds of the old 6.6, so the waiting time now comes from the queue. Using 8 CPU threads made no difference.
- The GPU could not be tried, because faster-whisper needs NVIDIA's cuBLAS 12 library, which is not installed.
- Each transcript still heard 13 of the 14 spoken words.

## December 5 room a picture takes (B01-IMG-001)

scripts/measure_image_tokens.py sent drawn pictures, prepared as the chat service prepares them, to Qwen3-VL-4B and compared the model's own prompt-token count with and without each one. Results are in evaluation/image_tokens.json.

| Picture as sent | As the model sees it | Tokens |
|---|---|---|
| 4000 × 4000, or 1024 × 1024 | 1024 × 1024 | 1,026 |
| 4032 × 3024 phone photo, either way up | 1024 × 768 | 770 |
| 1920 × 1080, either way up | 1024 × 576 | 578 |
| 3000 × 800 panorama, either way up | 1024 × 273 | 290 |
| 640 × 480 | 640 × 480 | 302 |
| 300 × 300 | 300 × 300 | 83 |

The service shrinks every picture to fit 1024 × 1024, so no picture takes more than 1,026 tokens. The allowance of 1,100 used when trimming long conversations is therefore enough. A test now checks it against this file, and another checks that large pictures are shrunk before the model sees them.

A 1024 × 1024 picture was then sent through the chat endpoint to the real model after six earlier messages of 600 and 2,390 characters, in Bengali, English and Bengali numerals. All six were answered. In the longest Bengali conversations only the question itself fit beside the picture; in English three of seven messages did. The quality of the replies was not reviewed. One Bengali reply did not describe the picture, and others called a red square "ice".

## December 5 photos shrunk in the browser (B01-IMG-002)

The app now prepares a chosen photo before sending it (src/photo.js). A photo that already fits 1024 × 1024 and 2 MB is sent unchanged, byte for byte. A larger one is shrunk to fit 1024 × 1024, the size the service already reduced it to before the model saw it. It is saved as lossless PNG, or as JPEG at quality 95 only when the PNG would be over 2 MB; the service itself re-encodes every picture as JPEG at quality 85. The photo's own orientation is applied. Files up to 20 MB can now be chosen.

Checked in Chrome through the Vite dev server with photos drawn in the browser:

| Photo chosen | Sent |
|---|---|
| 4032 × 3024 JPEG, grainy, 4.8 MB | 1024 × 768 PNG, 1.2 MB |
| 3024 × 4032 JPEG, grainy, 4.8 MB | 768 × 1024 PNG, 1.2 MB |
| 1170 × 2532 screenshot PNG, 2.1 MB | 473 × 1024 PNG, 0.24 MB |
| 6000 × 1600 panorama JPEG, 2.2 MB | 1024 × 273 PNG, 0.34 MB |
| 800 × 600 JPEG, 0.07 MB | unchanged, the same bytes |
| 1000 × 1000 PNG of pure noise, 2.9 MB | 1000 × 1000 JPEG, 0.83 MB |
| 1600 × 800 JPEG tagged to be turned 90° | 512 × 1024, turned the right way |

Shrinking took about 1.2 seconds a photo, 2.5 for the noise picture. Through the app's attach button, a 4.7 MB phone photo that was refused before is now attached as 1024 × 768. Not checked: Safari, Firefox, phones, real camera photos, and sending to the model through the app.

## December 5 erasure record loss (REVIEW-FIX-003)

Astra's loss drill was repeated as tests. With the record deleted, emptied, replaced by another installation's record or by an older copy of its own, the accounts answer 503 and the files are left untouched; nothing is recreated. Restores refuse a backup of other accounts or one newer than the record, before anything is replaced; the operator command exits with 2 and the database bytes are unchanged. A current copy put back is accepted. The disaster procedure withdraws every password.

64 account tests passed, 387 backend tests in all, and 19 JavaScript tests. Ten guards were broken one at a time; each made a test fail. Three did not at first, because an earlier check caught the same case. Those tests were changed so that each check alone stands between the case and success.

## December 5 Bengali numerals (P1-NUM-001)

Before: `কলকাতার পঞ্জিকা ২০২৬-১২-০৫` answered "১৯০০–২১০০ সালের একটি বৈধ তারিখ দিন।", because the date parser accepted only ASCII digits. After: the same question, and the same date written as ৫ ডিসেম্বর ২০২৬, ৫ই ডিসেম্বর, ২০২৬, ২০২৬ সালের ৫ ডিসেম্বর and December 5, 2026, each give the identical answer: Kolkata, sunrise 06:02:20, Krishna Dvadashi, Chitra, Saubhagya, Kaulava. This matches Astra's Drik comparison for that day.

A birth chart from জন্মছক কলকাতা ১৯৯৯ সালের ২রা ডিসেম্বর দুপুর ২টা ৩০ মিনিটে is identical to one from 1999-12-02 14:30. সন্ধ্যা ৬টা ৪০ মিনিটে corrects a saved 18:15 to 18:40. ০৫/১২/২০২৬, ২টা ৩০ মিনিটে with no part of the day, ১৫ বৈশাখ ১৪৩৩ and ৩১ ফেব্রুয়ারি ২০২৬ are each asked about, and nothing is calculated or saved until they are answered.

81 new tests (65 for the reader, 16 through the chat endpoint with the model switched off); 468 backend tests and 22 JavaScript tests passed. Fourteen guards were broken one at a time, and each made a test fail. জন্মছক কলকাতা ২ ডিসেম্বর ১৯৯৯ দিবাগত রাত ২টা ১০ মিনিট gives the same chart as 1999-12-03 02:10; without দিবাগত the date is asked about.

## December 5 moonrise and moonset (P1-ASTRO-001)

Against 120 US Naval Observatory cases (10 places from Singapore to Tromsø, 1905 to 2100): all events agree in existence, including 26 days without a moonrise or moonset. Largest difference 34 s outside the Arctic and 63 s at Tromsø; the reference is rounded to the minute. Against Drik Panchang's published times for London, Kolkata and Tokyo, the Drik convention (Moon's centre, no refraction, sunrise-to-sunrise day) reproduces all six within 23 s. Full method: verification/MOON_RISE_SET_VALIDATION.md.
