# Astra review queue

Nothing here has been independently reviewed. Claude wrote the code and the tests. The commits are stacked, so review and merge them in this order. Full backend suite at 3e0692b: 167 passed.

## AR-001: Glossary retrieval

- Task, branch, commit: P2-RAG-001, codex/claude-active, 4381238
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
