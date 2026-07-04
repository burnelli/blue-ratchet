# PROSTHESIS V0 — Build Brief for Claude Code

Executive-function prosthesis as a multi-tenant Telegram bot. BYO Anthropic API key per user. Purpose: eliminate state decay between work bursts, drive initiation cost to zero. The bot pushes; the user never pulls.

**Hard scope constraint: two days of build. No frontend. No webhooks (long polling). Text only in V0 (no voice transcription). If a feature exceeds ~50 lines, cut it.**

## Stack

- Python 3.11, single process
- `python-telegram-bot` (long polling)
- SQLite, WAL mode
- APScheduler (per-user cron)
- `anthropic` SDK — one client per user, instantiated per call with their key
- `cryptography` (Fernet/AES-256-GCM) with `MASTER_KEY` env var for key encryption at rest
- Deploy: $5 VPS, systemd unit, single file DB, daily `sqlite3 .backup` cron

## Models (billed to user's key)

- **Haiku**: capture parsing (prompt 3)
- **Sonnet**: briefing, decomposition, weekly review (prompts 1, 2, 4)

## Schema

```sql
users(
  id INTEGER PK,
  telegram_id INTEGER UNIQUE NOT NULL,
  api_key_enc BLOB NOT NULL,
  tz TEXT DEFAULT 'Africa/Nairobi',
  interrupt_time TEXT DEFAULT '07:30',   -- HH:MM local
  review_day INTEGER DEFAULT 6,          -- 0=Mon
  created_at TEXT
)

projects(
  id INTEGER PK,
  user_id INTEGER FK,
  name TEXT NOT NULL,
  status TEXT CHECK(status IN ('active','dormant','archived')) DEFAULT 'active',
  last_touched TEXT,
  UNIQUE(user_id, name)
)

ledger(
  id INTEGER PK,
  user_id INTEGER FK,
  project_id INTEGER FK,
  ts TEXT NOT NULL,
  type TEXT CHECK(type IN ('capture','decision','blocker','switch','kill')),
  content TEXT NOT NULL              -- structured JSON: {did, decided_why, state, next, blocked}
)
-- append-only: no UPDATE or DELETE paths on ledger, ever

actions(
  id INTEGER PK,
  user_id INTEGER FK,
  project_id INTEGER FK,
  content TEXT NOT NULL,             -- the single physical action, context inlined
  est_minutes INTEGER DEFAULT 40,
  status TEXT CHECK(status IN ('queued','offered','active','done','skipped')) DEFAULT 'queued',
  skip_count INTEGER DEFAULT 0,      -- ≥2 → downsize on next decomposition
  offered_at TEXT
)

sessions(
  id INTEGER PK,
  user_id INTEGER FK,
  project_id INTEGER FK,
  action_id INTEGER FK,
  started_at TEXT,
  ends_at TEXT,                      -- started_at + est_minutes
  state TEXT CHECK(state IN ('open','awaiting_capture','closed'))
)
```

## Scheduler design

APScheduler, three job families, all timezone-aware per user:

1. **Daily interrupt** — one job per user at `interrupt_time`. Picks top queued action (priority: active session's project → most-recently-touched active project), sends offer message with GO/SWAP/SKIP inline keyboard.
2. **Timer expiry** — one-shot job created on session start, fires at `ends_at`: "Stop. Capture: what happened, what changed, what's next?" Session → `awaiting_capture`. If no capture within 2h, re-nag once, then auto-close with `content: {did:"uncaptured session", next:"reconstruct state"}`.
3. **Weekly review** — per user at `review_day` 18:00. Runs Resurrector (projects with `last_touched` > 14 days → offer micro-action or kill, inline buttons) then Reviewer (prompt 4 narrative).

On process restart: rebuild all jobs from `users` + open `sessions` tables. Jobs are derived state, never persisted.

## Commands

- `/start` — onboarding: request API key → validate with a 1-token Haiku ping → encrypt, store, delete the user's key message from chat → ask interrupt time → ask first project + current state (seeds ledger)
- `/go` — start session on offered action (also inline button)
- `/swap <project>` — forces 2-min capture on current project first, then compiles briefing (prompt 1) for target, arms timer
- `/skip` — re-queue, increment skip_count, no guilt copy
- `/capture` — freeform state dump anytime, parsed by prompt 3
- `/new <project>` — create project, prompt for intention → decompose (prompt 2)
- `/kill <project>` — archive with final ledger entry
- `/key` — rotate API key; `/revoke` — delete key, pause all jobs
- `/time HH:MM` — change interrupt time

## The four prompts

Store as templates in `prompts.py`. All receive ledger rows as JSON, newest first, capped at last 30 entries per project.

**1. State Compiler (Sonnet)** — input: project name, ledger entries. Output: cold-start briefing.
```
You are a state compiler for a person with SDAM and aphantasia: they retain
NO episodic memory of past sessions and cannot mentally simulate the work.
Write a re-entry briefing assuming total amnesia. Format:
- Last touched: <relative time>
- Where things stand: <physical/file state, 2-3 lines>
- Key decisions and WHY they were made: <bullets>
- Open blocker (if any): <one line>
- Next physical action: <one concrete step, all context inlined —
  locations of tools/files, exact starting point>
Under 120 words. No motivation talk. No summary of the project's purpose.
```

**2. Decomposer (Sonnet)** — input: intention + ledger. Output: one action.
```
Decompose this intention into the SINGLE next physical action. Rules:
- One action, 10-50 minutes, executable with zero further decisions
- Inline all context: where things are, exact starting point, what "done" looks like
- Never output a list, a plan, or a second step
- If skip_count >= 2, output a 10-minute-or-smaller version
  (e.g. "carry the board to the desk and clamp it" not "solder the section")
- Works for any domain: code, soldering, woodwork, plant systems, admin
Return JSON: {"action": str, "est_minutes": int}
```

**3. Capture Parser (Haiku)** — input: freeform user text. Output: structured ledger entry.
```
Parse this end-of-session capture into JSON:
{"did": str, "decided_why": str|null, "state": str, "next": str|null,
 "blocked": str|null, "project_hint": str|null}
Preserve the user's specifics verbatim (part numbers, EC values, file names,
line numbers). Do not editorialize. If a field is absent, null.
```
Bot then: appends to ledger, updates `last_touched`, marks action done, and if `next` is present, queues it via the Decomposer.

**4. Reviewer / Resurrector (Sonnet)** — input: 7 days of ledger across all projects + dormant list.
```
Part 1 — Progress narrative: this person cannot form a felt sense of progress.
Manufacture it from the record. Concrete, past-tense, specific: what shipped,
what got unblocked, what state advanced. Under 150 words. No praise inflation.
Part 2 — For each dormant project (provided), one micro-action (<=10 min)
that keeps it minimally alive. One line each.
```

## Key handling

- Fernet-encrypt on receipt, `MASTER_KEY` from env, never in repo
- Delete the Telegram message containing the raw key immediately after storing
- Never log keys or prompt payloads containing them; API errors logged as status codes only
- 401 from Anthropic → pause user's jobs, message: "Key invalid — /key to fix"
- Per-user spend is on their key; no metering needed in V0

## Multi-tenant notes

- Every query filtered by `user_id`; no shared state between users
- Rate-limit inbound messages per user (simple token bucket) so one user can't stall the poller
- LLM calls in a thread pool / async so a slow API call doesn't block other users' timers

## Build order (two days)

1. DB + models + `/start` onboarding + key encryption (½ day)
2. Capture flow: `/capture` → Haiku parse → ledger append (½ day)
3. Session loop: interrupt job → offer → GO → timer → forced capture (½ day)
4. `/swap`, `/skip`, `/new` + Decomposer (¼ day)
5. Weekly review job + Resurrector (¼ day)

## Explicitly out of scope for V0

Voice notes, web dashboard, streaks/gamification, calendar integration, migrations framework, Docker, webhook mode, payment/metering, any UI beyond Telegram messages and inline buttons.
