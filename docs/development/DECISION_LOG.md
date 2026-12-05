# DECISION LOG

Use the existing natal and Dasha engines for each turn. A clock correction belongs to the conversation unless the user explicitly edits a profile. Recalculation avoids serving stale results. The browser sends a selected snapshot; authenticated multi-user profile lookup is a later release dependency.

## Accounts and private storage (provisional, B01-AUTH-001)

Problem: every caller shared one service credential, so the backend could not tell users apart, and profiles and history existed only in the browser.

Decision: store accounts in one SQLite file using Python's standard library, with numbered migrations. Access needs an invitation. Passwords use scrypt with N=32768, r=8, p=3. Sessions are random bearer tokens stored as hashes, so they can be revoked and will work in a mobile app. Ownership is part of every SQL query.

Alternatives: PostgreSQL adds a service that about 100 registered users do not need. Signed stateless tokens cannot be revoked without storing them anyway. Cookies would need cross-site request protection and suit a mobile app less well. Email sign-up would collect an address and need a mail service, so recovery uses a one-hour code issued by the operator.

Consequences: no new dependencies. Signing in takes about one second on the development machine, and at most two password checks run at once. History is off by default. Deleted data is overwritten in the database, but earlier backups still contain it. There is no migration of profiles already saved in browsers.
