# Stella engineering instructions

Start in your assigned worktree. Read HANDOVER.md, docs/development/TASK_REGISTRY.md and the most recent evaluation evidence. Inspect git status and the shared task claims before editing. Claim a bounded task. Coordinate overlapping files with the current owner.

Astra owns calculation contracts, factual verification and architecture. Claude owns implementation and independent review. Luna owns fixtures, reproducibility and infrastructure checks. An available engineer may take over after the previous owner checkpoints and releases the claim.

Keep astronomical facts in deterministic engines, interpretations in sourced rules, and knowledge access scoped by character and consent. Preserve Stella and Rhea's existing interfaces. Use synthetic fixtures for tests. Keep private profiles, recordings, tokens and model weights outside commits.

Run the relevant tests and review the staged diff. Record the branch, commit, actual results, unresolved limitations and next action before handoff. Use a separate reviewer for changes to privacy, calculations or shared interfaces. Merge reviewed branches without rewriting shared history. Keep services on loopback and coordinate expensive GPU work through scripts/agents/coordinate.py.
