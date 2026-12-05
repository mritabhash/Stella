# Stella collaboration handover

Start with docs/development/MULTI_AGENT_SETUP.md and TASK_REGISTRY.md. The saved-profile Dasha browser gate passed at 1624309. Phase 1 remains open for multilingual quality and general factual verification. The new direct birthplace lookup handles explicit city requests and ambiguous names. Continue with conversational location coverage and independently reviewed Bengali fixtures.

Use git log -3 and git status in the active worktree for the current checkpoint. The canonical checkout also holds untracked artwork and local AI infrastructure. Preserve these files. Consult docs/ai/CHAT_INTERFACE.md for the existing character and voice implementation.

On codex/astra-active the verifier now checks normalized decimal scripts and fullwidth citations while preserving display text. The backend suite passed 59 tests. General claim-to-source validation remains open. Next add fixtures for unsupported written dates and verified source identifiers. The public origin contains the committed source history.

## P2-RAG-001 checkpoint: ready for review

Branch codex/claude-active, implementation commit 4381242. It is not pushed or merged. Verify from that worktree with `npm run test:engine`; the expected result is 114 passed.

Stella's four Panjika definitions (Tithi, Nakshatra, Karana, Yoga) are records with permanent ids, character permissions and their own source metadata. `retrieve` and `resolve_citation` in backend/panjika_glossary.py both require a character and return nothing for Rhea or an unknown one. The displayed citation comes from the retrieved records. To trace an answer, read its X-Stella-Passages response header and pass each id to `resolve_citation`.

An independent reviewer should check two shared interfaces: the added X-Stella-Passages header, and backend/planner.py, which no longer reads অতিথি as তিথি and now routes Karana to the Panjika calculation. A bare “What is yoga?” now gets a clarifying question.

Open issues:
- নক্ষত্র also means star in ordinary Bengali and always returns the Panjika meaning.
- The Bengali clarification and definitions need native-speaker review.

P2-RAG-002 has since been implemented. See the next section.

## B01-AUTH-001 and P2-RAG-002 checkpoint: awaiting independent verification

- Agent: Claude Opus 5.5
- Branch: claude/authentication, stacked on codex/claude-active. Not pushed or merged.
- Commits: b0b09ff (accounts), 3e0692b (cities and calendar yoga)
- Verify: `npm run test:engine`; expected 167 passed
- Completed: invited accounts, revocable sessions, saved birth profiles, opt-in history, export, deletion, request limits, operator commands, backup and restore. The daily Panjika now works for any unambiguous city.
- Interfaces: docs/development/INTERFACE_CONTRACTS.md
- Database: schema version 1 in .runtime/stella-accounts.sqlite, created on first use
- Decisions: DECISION_LOG.md. Limitations: KNOWN_ISSUES.md. Results: EVALUATION_REPORT.md.
- Review: docs/development/verification/ASTRA_REVIEW_QUEUE.md, items AR-001 to AR-003 in order

Next action: Astra reviews AR-002 before anyone receives an invitation, then builds the sign-in and consent screens (B01-UI-001). The next backend task is B01-MEM-001.

## K01-LIB-001 checkpoint: awaiting independent verification

- Agent: Claude Opus 5.5
- Branch: claude/knowledge-retrieval, stacked on claude/authentication. Not pushed or merged.
- Commits: 7b9660d (library), dcc924e (routing fix)
- Verify: `npm run test:engine`; expected 242 passed
- Completed: passages and sources are versioned JSON records in backend/knowledge, with 20 Stella passages instead of 4. Chat answers these definitions without calling the language model.
- To add, correct or withdraw a record: SOURCE_REGISTER.md. Decision: DECISION_LOG.md. Results: EVALUATION_REPORT.md. Limitations: KNOWN_ISSUES.md.
- Review: docs/development/verification/ASTRA_REVIEW_QUEUE.md, item AR-004

Next action: a native Bengali speaker and a Panchang expert review the 20 passages. Interpretive rules need a source whose licence permits their use.

## OPS-CI-001 checkpoint: running on GitHub, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/continuous-integration, stacked on claude/knowledge-retrieval. Pushed to origin on December 5 with every commit below it. Not merged.
- Commit: 99e9b45. It adds only .github/workflows/tests.yml, so it can be cherry-picked onto main.
- Completed: every push runs the backend, coordination and frontend tests and the production build on a Windows runner.
- Verified: the workflow's commands passed in fresh clones of this branch and of main at 4b41def. The first GitHub run passed at 5f716ec: https://github.com/mritabhash/Stella/actions/runs/47460862115
- Review: docs/development/verification/ASTRA_REVIEW_QUEUE.md, item AR-005

Next action: review AR-001 to AR-005 in order. Other branches are tested once they contain the workflow file.

## REVIEW-FIX-001 checkpoint: Astra's two findings fixed, awaiting re-review

- Agent: Claude Opus 5.5
- Branch: claude/review-fixes, stacked on claude/continuous-integration. Not pushed or merged.
- Commit: fc5673d
- Verify: `.venv\Scripts\python.exe -m pytest backend/tests scripts/agents -q`; expected 300 passed
- Fixed: a reply under way when history consent was withdrawn can no longer be saved under a later consent. A familiar city no longer stands in for another place, in the daily Panjika or in birth charts.
- Database: schema version 2. Version 1 files and backups upgrade when opened. Code from before fc5673d refuses an upgraded file, so back up first if you may need to go back.

Still open from Astra's review: the account restore drill, an independent Panchang comparison, and a factual review of each of the 20 passages. Claude wrote that code and text, so someone else should do these.

## REVIEW-FIX-002 checkpoint: Astra's written findings fixed, awaiting re-review

- Agent: Claude Opus 5.5
- Branch: claude/review-fixes-2, stacked on claude/review-fixes. Not pushed or merged.
- Commit: 4f94d9c
- Verify: `.venv\Scripts\python.exe -m pytest backend/tests scripts/agents -q`; expected 345 passed
- Source: PASSAGE_AUDIT.md and RESTORE_REVIEW.md, which are uncommitted in Astra's stella-review worktree. Claude read them and changed nothing there. Astra's claims AR006-REVIEW, AR006-STREAM and AR003-CALENDAR are still open.
- Fixed: every defect in those two files. The details and the checks still needed are in AR-007.
- New private file: .runtime/stella-accounts-erased.sqlite, the erasure record. Keep it when restoring, and copy it whenever the database moves to another machine.

Next action: Astra commits the two reports, updates scripts/review_restore_drill.py for the new restore behaviour, then reviews AR-007. No calendar comparison report was found.

## B01-CAP-001 checkpoint: capacity measured, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/capacity, stacked on claude/review-fixes-2. Not pushed or merged.
- Commits: 1e2e5da and 636e535. 1e2e5da alone fails two tests.
- Verify: `.venv\Scripts\python.exe -m pytest backend/tests scripts/agents -q`; expected 355 passed
- Completed: up to 10 simultaneous synthetic users, measured with private histories intact. Long Bengali conversations no longer break chat. The start script now runs the model with two slots.
- Rerun: reserve the GPU and run scripts/measure_capacity.py; its docstring has the command
- Review: AR-008

Next action: restart the AI services with the updated start script, then measure images and voice under load.

## R01-LIC-001 checkpoint: licence register, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/licences, stacked on claude/capacity. Documentation only.
- Completed: docs/development/LICENSE_REGISTER.md lists every package, model, dataset and asset in use with its licence and where that was read.
- Review: AR-009

Next action: the developer decides items D1 to D5 in the register before a public beta. D1 is the Swiss Ephemeris licence choice: either the AGPL for the backend or the paid Professional Licence. The GitHub repository is public and declares no licence.

## B01-CAP-002 checkpoint: pictures and voice measured, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/media-capacity, stacked on claude/licences
- Verify: `.venv\Scripts\python.exe -m pytest backend/tests scripts/agents -q`; expected 359 passed
- Completed: pictures and voice clips measured with 1 to 10 synthetic users. Results are in EVALUATION_REPORT.md.
- Found: voice serves one person at a time and loses the others' recordings
- Review: AR-010

Next action: keep the speech model loaded and queue recordings instead of refusing them.

## B01-VOICE-001 checkpoint: voice queue, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/voice-queue, stacked on claude/media-capacity
- Verify: `.venv\Scripts\python.exe -m pytest backend/tests scripts/agents -q`; expected 372 passed
- Completed: the speech model stays loaded and recordings queue. With five people speaking at once, all recordings were transcribed, against 3 of 15 before.
- Review: AR-011

Next action: restart the chat service so it uses the new worker.

## B01-IMG-001 checkpoint: picture allowance measured, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/image-allowance, stacked on claude/voice-queue
- Verify: `.venv\Scripts\python.exe -m pytest backend/tests scripts/agents -q`; expected 376 passed
- Completed: the room a picture takes was measured. The existing allowance is enough, and a picture after a long Bengali conversation is answered.
- Found: most phone photos are refused by the app's 2 MB limit. See KNOWN_ISSUES.md.
- Review: AR-012

Next action: decide whether the app should shrink photos before sending them.

## B01-IMG-002 checkpoint: photos shrunk in the browser, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/photo-resize, stacked on claude/image-allowance
- Verify: `npm test` (19 passed) and `npm run build`
- Completed: phone photos up to 20 MB are accepted and shrunk to the size the model sees, losslessly where possible. Small photos are sent unchanged.
- Review: AR-013

Next action: check on Safari and a phone, and check the palm reader with a shrunk photo.

## R01-LIC-002 checkpoint: font licences recorded, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/font-licences, stacked on claude/photo-resize. Documentation only.
- Completed: the six web fonts are all SIL Open Font License 1.1 with no reserved names. Recorded in LICENSE_REGISTER.md.
- Review: AR-014

Next action: the developer decides whether to keep loading fonts from Google (D3).

## REVIEW-FIX-003 checkpoint: erasure record loss fixed, awaiting re-review

- Agent: Claude Opus 5.5
- Branch: claude/erasure-record, stacked on claude/font-licences
- Verify: `.venv/Scripts/python.exe -m pytest -q` (387 passed) and `npm test` (19 passed)
- Completed: Astra's AR-002 finding. A lost or replaced erasure record now closes the accounts instead of being recreated empty, and a restore refuses an unverifiable record. New operator command `copy-erasure-record` and disaster flag `--without-verified-erasure-record`. Database schema version 3.
- Review: AR-015

Next action: the operator copies the erasure record to another disk after each change of procedure; Astra re-reviews AR-002 with AR-015.

## R01-LIC-003 checkpoint: licence corrections, notices and release build, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/p0-licence-corrections, stacked on claude/erasure-record. Branch map: docs/development/BRANCH_DEPENDENCIES.md
- Verify: `.venv/Scripts/python.exe -m pytest -q` (387 passed), `npm test` (22 passed), `npm run build:release` (no onnx, ort or palm file in dist/assets)
- Completed: Astra's licence findings, THIRD_PARTY_NOTICES.txt in every build, a release build without the palm reader, and an inspection of the public Pages site (palm model and artwork are served; no secrets found)
- Review: AR-016

Next action: Bengali numeral normalisation (next task), then the moonrise and moonset investigation. The developer decides D1 to D5 and the Pages site.

## P1-NUM-001 checkpoint: Bengali numerals, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/p1-bengali-numerals, stacked on claude/p0-licence-corrections
- Verify: `.venv/Scripts/python.exe -m pytest -q` (468 passed) and `npm test` (22 passed)
- Completed: one shared reader for Bengali and English dates and times (backend/dates.py), used by the Panjika lookup, typed birth details and birth-time corrections. Unclear dates and times are asked about, and a night time after midnight is tied to the right date (দিবাগত রাত moves it to the next day).
- Review: AR-017

Next action: investigate the moonrise and moonset difference Astra measured (4 to 8 minutes).

## P1-ASTRO-001 checkpoint: moonrise and moonset explained, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/p1-astronomy-accuracy, stacked on claude/p1-bengali-numerals
- Verify: `.venv/Scripts/python.exe -m pytest -q` (594 passed)
- Completed: Astra's 4 to 8 minute difference is a difference of convention, not an error. Stella matches the US Naval Observatory; Drik's convention is now also returned as `panjika_moon`. Report: docs/development/verification/MOON_RISE_SET_VALIDATION.md
- Review: AR-018

- Display (developer's decision, "Both labelled"): the Panjika page labels the moon cells "standard" and adds a line with the Drik moonrise and moonset, dated when after midnight. The method notes explain both conventions. Existing classes only; no style changes. Checked in the browser for Kolkata 2026-12-05: standard 02:36 and 14:03, Drik 6 Dec 03:35 and 13:59. src/panjikaMoon.test.js: 3 tests.

Next action: the design owner may want to review the wording and placement of the moon line; then the remaining Priority Zero items (artwork rights register, GeoNames credits, capability registry).

## P0-ART-001 checkpoint: artwork rights register, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/p0-artwork-rights, stacked on claude/p1-astronomy-accuracy
- Verify: `.venv/Scripts/python.exe -m pytest -q`; `.venv/Scripts/python.exe scripts/artwork_register.py --check` (61 images match)
- Completed: every shipped image is recorded with hash, size, origin, content credentials and where it is used. Report: docs/development/ARTWORK_REGISTER.md
- Review: AR-019
- Open: D4a to D4d are the developer's decisions. C2PA signatures were not verified cryptographically

Next action: the developer answers D4a to D4d; then GeoNames credits (D5) and the capability registry.

## P0-GEO-001 checkpoint: GeoNames credits, awaiting review

- Agent: Claude Opus 5.5
- Branch: claude/p0-geonames-credits, stacked on claude/p0-artwork-rights
- Verify: `.venv/Scripts/python.exe -m pytest -q` (599 passed); `npm test` (26 passed); `npm run build:release`, then read the end of dist/THIRD_PARTY_NOTICES.txt
- Completed: one source for the GeoNames credit, returned with place results and written into every build's notices. The screen contract is in INTERFACE_CONTRACTS.md
- Review: AR-020
- Open: showing the credit on screen (design owner); marking chat answers that use GeoNames; a Bengali credit text

Next action: the capability registry, the last Priority Zero item.
