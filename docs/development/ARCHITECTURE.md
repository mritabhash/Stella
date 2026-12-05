# ARCHITECTURE

Vite proxies Stella-only requests to the credentialed loopback FastAPI service. Chat carries an optional explicitly granted profile and bounded typed continuation state. The backend recomputes periods from the natal engine. A profile revision binds corrections and reference year to the same inputs. The browser stores continuation on the assistant turn and scopes history by grant. General Qwen generation is a separate path.

The chat service also hosts /api/account (backend/accounts.py), backed by a private SQLite file (backend/store.py). Signed-in chat requests can name saved profiles and a conversation by id. The service loads them for that user and then runs the same routing as anonymous requests. See INTERFACE_CONTRACTS.md.
