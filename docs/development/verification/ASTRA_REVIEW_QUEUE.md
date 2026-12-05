# Astra review queue

Astra has begun reviewing. The two defects reported so far are fixed under AR-006, and no item has been approved yet. Claude wrote the code and the tests. The commits are stacked, so review and merge them in this order. Full backend suite: 167 passed at 3e0692b 242 at dcc924e and 298 at fc5673d.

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
