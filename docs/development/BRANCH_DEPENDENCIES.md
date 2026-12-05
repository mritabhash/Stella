# Branch dependencies

Checked 2026-12-05 with `git merge-base --is-ancestor` after `git fetch`. Nothing below is merged into `main` (4b41def). Every Claude branch is one straight line: each branch contains all the branches above it, so merging a branch also merges its predecessors. Review and merge from the top down. GitHub Actions "Tests" passed on every pushed tip listed.

| # | Branch | Tip | Predecessor | Commits added | Review items | Pending findings |
|---|---|---|---|---|---|---|
| 0 | `main` | 4b41def | — | — | — | — |
| 1 | `codex/claude-active` | 92ca272 | `main` | 2 | AR-001 | — |
| 2 | `claude/authentication` | 0f66047 | 1 | 3 | AR-002, AR-003 | AR-002 erasure-record loss, fixed in 15 |
| 3 | `claude/knowledge-retrieval` | 68572be | 2 | 3 | AR-004 | Astra's knowledge re-review (uncommitted, in `stella-review`) |
| 4 | `claude/continuous-integration` | 9407b81 (GitHub has 5f716ec, one commit behind; 9407b81 reached GitHub inside branch 5) | 3 | 3 | AR-005 | — |
| 5 | `claude/review-fixes` | 7d07069 | 4 | 2 | AR-006 | — |
| 6 | `claude/review-fixes-2` | f1e7503 | 5 | 2 | AR-007 | — |
| 7 | `claude/capacity` | a5e5c3f | 6 | 3 | AR-008 | — |
| 8 | `claude/licences` | 9647839 | 7 | 1 | AR-009 | Corrections, addressed in 16 |
| 9 | `claude/media-capacity` | 5aa55f7 | 8 | 1 | AR-010 | — |
| 10 | `claude/voice-queue` | 31cb50b | 9 | 1 | AR-011 | — |
| 11 | `claude/image-allowance` | 2394ae1 | 10 | 1 | AR-012 | — |
| 12 | `claude/photo-resize` | bc6656b | 11 | 1 | AR-013 | — |
| 13 | `claude/font-licences` | 9984492 | 12 | 2 | AR-014 | Inter link, addressed in 16 |
| 14 | `claude/erasure-record` | c8e4b03 | 13 | 1 | AR-015 | — |
| 15 | `claude/p0-licence-corrections` | b55af86 | 14 | 1 | AR-016 | — |
| 16 | `claude/p1-bengali-numerals` | 366f0b9 | 15 | 3 | AR-017 | — |
| 17 | `claude/p1-astronomy-accuracy` | 0ba097c | 16 | — | AR-018 | — |
| 18 | `claude/p0-artwork-rights` | c353b95 | 17 | — | AR-019 | — |
| 19 | `claude/p0-geonames-credits` | see `git log` | 18 | — | AR-020 | — |

Other worktrees: `main` in build-her-use-your-image-gen, `codex/astra-active` and `codex/luna-active` (Astra and Luna), and `codex/ar006-review` in `stella-review`, which holds Astra's uncommitted review reports. Those are not Claude's to change.

Why branch 15 is stacked: it edits the licence register, review queue, task registry and handover, which only exist in their current form on branch 14. A branch from `main` would conflict with every one of them.

To recheck: `git merge-base --is-ancestor A B && echo yes` for each adjacent pair, and `gh run list --branch BRANCH --limit 1`.
