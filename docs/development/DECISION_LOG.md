# DECISION LOG

Use the existing natal and Dasha engines for each turn. A clock correction belongs to the conversation unless the user explicitly edits a profile. Recalculation avoids serving stale results. The browser sends a selected snapshot; authenticated multi-user profile lookup is a later release dependency.

## Accounts and private storage (provisional, B01-AUTH-001)

Problem: every caller shared one service credential, so the backend could not tell users apart, and profiles and history existed only in the browser.

Decision: store accounts in one SQLite file using Python's standard library, with numbered migrations. Access needs an invitation. Passwords use scrypt with N=32768, r=8, p=3. Sessions are random bearer tokens stored as hashes, so they can be revoked and will work in a mobile app. Ownership is part of every SQL query.

Alternatives: PostgreSQL adds a service that about 100 registered users do not need. Signed stateless tokens cannot be revoked without storing them anyway. Cookies would need cross-site request protection and suit a mobile app less well. Email sign-up would collect an address and need a mail service, so recovery uses a one-hour code issued by the operator.

Consequences: no new dependencies. Signing in takes about one second on the development machine, and at most two password checks run at once. History is off by default. Deleted data is overwritten in the database, but earlier backups still contain it. There is no migration of profiles already saved in browsers.

## Knowledge library and search (provisional, K01-LIB-001)

Problem: glossary records lived in Python code, with no licence, review state, revision or way to withdraw a source.

Decision: keep records in versioned JSON files, validated and loaded into memory when the service starts. Match the concept a question names, using word lists in English, Bengali and Romanised Bengali. Do not add embeddings or a vector database.

Reason: on 47 held-out questions, concept matching returned exactly the expected passages for 43. The cached multilingual MiniLM model managed 24 and answered three unrelated questions. Using it as a fallback changed no result. It would also need a separate service, because the application environment has no PyTorch.

Alternatives: SQLite full-text search splits Bengali words at vowel signs. Only one embedding model was tested, so another might do better.

Revisit when the library holds long passages or many sources, where word lists stop being practical. Rerun scripts/evaluate_retrieval.py with new held-out questions first.

Consequences: each new concept needs its own word lists. Changes take effect after a restart.

## City names in free text (provisional, REVIEW-FIX-001)

Problem: a preset city's coordinates were used wherever its name appeared, even inside the name of another place.

Decision: use a city only when the words beside it are on a short list of ordinary question words. Otherwise ask.

Alternative: a list of words that signal another place, such as “new” or “Ontario”, would miss every name not on it. The cost of the chosen rule is an extra question for some clear requests.

## Restoring accounts (provisional, REVIEW-FIX-002)

Problem: a backup returned deleted records, old consent and replaced passwords.

Decision: follow Astra's beta decision to restore with history off and keep a durable record of deletions outside the backup. The record is a second SQLite file, attached to every connection so that a deletion and its record are committed together. It holds random ids and password fingerprints, not content.

Alternative: editing each backup after every deletion would fail for copies stored elsewhere.

Consequences: losing the erasure record weakens the guarantee, so it must be kept apart from the backups and never replaced by an older copy.

## Two replies at once (provisional, B01-CAP-001)

Problem: with one reply at a time, the tenth simultaneous user waited about 19 seconds for long answers.

Decision: run the model with two slots and 8192 tokens of context, so each conversation keeps 4096 tokens.

Reason: it nearly halved waiting at 10 users and added about 0.6 GiB of GPU memory. Four slots helped more but left too little memory for images and other programs.

Revisit when images are measured under load, or on a card with more memory.
