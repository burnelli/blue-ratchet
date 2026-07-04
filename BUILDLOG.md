# BUILDLOG

## Entry 0 — 2026-07-04 — repo initialized, nothing built.

## Entry 1 — 2026-07-04 — Session 1: skeleton + DB layer

**Built:**
- Repo skeleton: `pyproject.toml` (python-telegram-bot, apscheduler, anthropic, cryptography deps), `src/` layout (`bot.py`, `db.py`, `schema.sql`, `prompts.py`, `scheduler.py`, `handlers/`), `.env.example` (TELEGRAM_TOKEN, MASTER_KEY), `.gitignore`, `.claude/agents/implementer.md` + `.claude/agents/researcher.md` per CLAUDE.md's model policy.
- `src/prompts.py` — the four LLM prompt templates copied verbatim from prd.md (State Compiler, Decomposer, Capture Parser, Reviewer/Resurrector). Written directly by orchestrator, not delegated, per CLAUDE.md.
- `src/schema.sql` — five tables (users, projects, ledger, actions, sessions) verbatim from prd.md §Schema, `PRAGMA journal_mode=WAL;` at top. UNIQUE(user_id, name) on projects. CHECK constraints on projects.status, ledger.type, actions.status, sessions.state preserved exactly.
- `src/db.py` — raw-SQL SQLite layer, no ORM. `connect()` opens DB (path from `DB_PATH` env var, default `prosthesis.db`), sets WAL + `foreign_keys=ON`, runs schema.sql idempotently (`CREATE TABLE IF NOT EXISTS`). Generic `execute`/`fetchone`/`fetchall` helpers, always parameterized (never string-formatted). Per-table insert/get/update/delete helpers for users, projects, actions, sessions — all filtered by user_id where applicable.

**Decisions & why:**
- schema.sql + db.py delegated to the `implementer` subagent per CLAUDE.md model policy (clearly-specified DB layer boilerplate, no design decisions). Key encryption, prompts.py, and scheduler logic were kept with the orchestrator, as mandated.
- Ledger has only `insert_ledger_entry`, `get_ledger_for_project`, `get_ledger_for_user` — no update/delete function exists for it, matching the append-only constraint from CLAUDE.md/prd.md. Verified by grep.
- FK columns (`user_id`, `project_id`, `action_id`) use `REFERENCES` clauses to make the FK relationship explicit in schema, since prd.md schema marks them "FK" — but did not add `NOT NULL` beyond what prd.md states, to avoid adding constraints beyond spec.
- `update_*` helpers take `**fields` and build `SET col = ?` from dict keys (trusted, code-supplied) with values always parameterized — not a string-formatting-of-user-input violation.
- No Fernet/key-encryption logic in db.py — `api_key_enc` stored/read as opaque BLOB, per session scope (reserved for orchestrator in a later session).

**Verified:** ran schema against a scratch DB — WAL mode active, UNIQUE(user_id,name) on projects raises IntegrityError on dup insert, CHECK constraint on actions.status raises IntegrityError on invalid value, round-trip insert/read works for all five tables.

**Current state:** repo skeleton, schema.sql, and db.py complete and tested standalone. bot.py, scheduler.py, and handlers/ are empty stubs — deliberately out of scope for this session.

**Known issues:** none.

**Next action:** Session 2 — `/start` onboarding + key encryption (orchestrator handles directly, touches Fernet/MASTER_KEY per CLAUDE.md), then capture flow (`/capture` → Haiku parse → ledger append).
