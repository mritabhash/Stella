# BETA READINESS

Local development only. Verified selected-profile Dasha scope with synthetic data. Release gates still open: broader compound and language evaluations; versioned knowledge and validated references; authenticated user isolation; licensed features; mixed workload capacity; physical mobile QA; backup, restore and rollback exercises.

Accounts, user isolation, backup and restore are implemented and tested on claude/authentication with synthetic data. The authenticated-isolation gate stays open until Astra's review and a sign-in screen. Rollback has not been exercised. Text chat was measured with up to 10 simultaneous synthetic users on one RTX 5060; images and voice were not.

Licensing: the register is in LICENSE_REGISTER.md. Decisions D1 to D5 are open.
