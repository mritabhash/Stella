# Stella collaboration handover

Start with docs/development/MULTI_AGENT_SETUP.md and TASK_REGISTRY.md. The saved-profile Dasha browser gate passed at 1624309. Phase 1 remains open for multilingual quality and general factual verification. The new direct birthplace lookup handles explicit city requests and ambiguous names. Continue with conversational location coverage and independently reviewed Bengali fixtures.

Use git log -3 and git status in the active worktree for the current checkpoint. The canonical checkout also holds untracked artwork and local AI infrastructure. Preserve these files. Consult docs/ai/CHAT_INTERFACE.md for the existing character and voice implementation.

On codex/astra-active the verifier now checks normalized decimal scripts and fullwidth citations while preserving display text. The backend suite passed 59 tests. General claim-to-source validation remains open. Next add fixtures for unsupported written dates and verified source identifiers. The public origin contains the committed source history.

## P2-RAG-001 checkpoint: ready for review

Branch codex/claude-active, implementation commit 4381238. It is not pushed or merged. Verify from that worktree with `npm run test:engine`; the expected result is 114 passed.

Stella's four Panjika definitions (Tithi, Nakshatra, Karana, Yoga) are records with permanent ids, character permissions and their own source metadata. `retrieve` and `resolve_citation` in backend/panjika_glossary.py both require a character and return nothing for Rhea or an unknown one. The displayed citation comes from the retrieved records. To trace an answer, read its X-Stella-Passages response header and pass each id to `resolve_citation`.

An independent reviewer should check two shared interfaces: the added X-Stella-Passages header, and backend/planner.py, which no longer reads অতিথি as তিথি and now routes Karana to the Panjika calculation. A bare “What is yoga?” now gets a clarifying question.

Open issues:
- “What is the yoga now in Kolkata?” reaches the language model unless the question says Panjika.
- A city outside Kolkata, Dhaka, London and Sydney is not recognised, so “What is the tithi in Tokyo?” returns the definition.
- নক্ষত্র also means star in ordinary Bengali and always returns the Panjika meaning.
- The Bengali clarification and definitions need native-speaker review.

After review and integration, the next task is P2-RAG-002 in TASK_REGISTRY.md, which covers the first two issues.
