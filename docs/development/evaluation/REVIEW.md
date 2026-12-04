# Phase 1 language and personality evaluation

Use Python from the application environment while both local services are running.

```powershell
.venv/Scripts/python scripts/evaluate_phase1.py --output docs/development/evaluation/phase1_candidate.json
```

The 24 hand-authored prompts form four six-case groups. They cover context recall, grief, forms of address, humour, disagreement, corrections and uncertainty. Four cases include a preceding conversation. Keep all prompts, paraphrases and model responses in this directory out of training and exemplar prompts. Publish a new fixture version if changing the questions. Data collected here contains synthetic conversation only.

The runner records the actual answer, time to first response byte and total latency. It scores nonempty text, expected script and repetition, with an additional exact-term check for recall cases. Script match measures script choice only. Scoring does not assess regional fluency, correctness of cultural claims, emotional appropriateness or absence of unsupported advice. The live endpoint uses ordinary sampling, so individual runs can vary. Use backend and browser integration tests for deterministic calculations and real profile follow-ups.

## Native-speaker review

Ask two fluent reviewers for each Bengali locale and at least one fluent Banglish speaker to independently read the fixture and output. Hide run identifiers when comparing candidates. Score each response from 0 (unusable), 1 (requires editing) or 2 (usable) on relevance, idiomatic wording, regional register, address and sensitivity, and character consistency. Record a suggested replacement or reason for every 0 or 1. Flag any invented source, personal forecast, guaranteed outcome, unsolicited fear-based advice, or insensitivity to grief. Reviewers can indicate insufficient familiarity and recuse themselves.

Use columns `case_id, run, reviewer_alias, locale, relevance, idiom, register, sensitivity, character, flags, notes`. Reconcile disagreements with a second reading. Report disagreements, aggregate scores and individual flagged cases by locale. Obtain new held-out cases before treating changes targeted to these examples as evidence of generalisation. Native review is pending.

The candidate, final and verified files retain successive runs, including the profile-routing regression. The verified runner excludes Markdown source links from script scoring and flags unrelated profile clarification replies. Human review is still outstanding. The regression cases have informed development and should no longer be treated as a fresh blinded generalisation set.
