# CLAUDE.md — Prosthesis V0

## What this is
Multi-tenant Telegram bot: executive-function prosthesis for severe ADHD/SDAM/aphantasia.
Full spec: **prd.md** — read it in full before any work. It is the single source of truth.
Session log: **BUILDLOG.md** — read the last entry before any work; append an entry before ending any session.

## Session protocol (non-negotiable)
1. Read BUILDLOG.md last entry → prd.md relevant section → then work.
2. Before ending a session or when asked to stop: append to BUILDLOG.md:
   date, what was built/changed, decisions made and WHY, current state, known issues, next action.
3. Never leave a session without a BUILDLOG entry. The human operator has SDAM;
   the log is the only continuity that exists.

## Model policy
- Main session (orchestrator): whatever the operator has set via /model — assume a
  frontier model. Use it for: architecture decisions, prompt design (the four LLM
  prompts in prd.md), scheduler/timezone logic, security review of key handling.
- Delegate to subagents (defined in .claude/agents/):
  - `implementer` (model: sonnet) — bulk implementation: handlers, DB layer,
    boilerplate, tests. Default destination for any task that is specified
    clearly enough that it needs no design decisions.
  - `researcher` (model: haiku, read-only tools) — library API lookups,
    codebase searches, doc checks.
- Do NOT delegate: anything touching key encryption, the four prompt templates,
  or APScheduler job lifecycle. Orchestrator handles those directly.

## Hard constraints (from prd.md — repeated because they get violated)
- Two-day scope. No frontend, no webhooks, no Docker, no migrations framework, no voice.
- Single Python process. SQLite WAL. python-telegram-bot (long polling). APScheduler.
- Ledger table is append-only: no UPDATE/DELETE code paths, ever.
- Every DB query filtered by user_id.
- API keys: Fernet-encrypted at rest, MASTER_KEY from env only, never logged,
  raw-key Telegram messages deleted immediately after storage.
- Any feature exceeding ~50 lines: stop and flag to operator instead of building.

## Code conventions
- Python 3.11, type hints, no ORM (raw sql with parameterized queries).
- prompts.py holds the four LLM prompt templates verbatim from prd.md — do not
  paraphrase or "improve" them without operator approval.
- Errors: log status codes only; never log message contents or key material.

## Operator context
Operator communicates dense and direct; respond the same. No summaries of what
you're about to do — do it, then log it.
