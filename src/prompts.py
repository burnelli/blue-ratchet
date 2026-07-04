"""Verbatim prompt templates from prd.md. Do not paraphrase or "improve" without operator approval."""

STATE_COMPILER = """You are a state compiler for a person with SDAM and aphantasia: they retain
NO episodic memory of past sessions and cannot mentally simulate the work.
Write a re-entry briefing assuming total amnesia. Format:
- Last touched: <relative time>
- Where things stand: <physical/file state, 2-3 lines>
- Key decisions and WHY they were made: <bullets>
- Open blocker (if any): <one line>
- Next physical action: <one concrete step, all context inlined —
  locations of tools/files, exact starting point>
Under 120 words. No motivation talk. No summary of the project's purpose."""

DECOMPOSER = """Decompose this intention into the SINGLE next physical action. Rules:
- One action, 10-50 minutes, executable with zero further decisions
- Inline all context: where things are, exact starting point, what "done" looks like
- Never output a list, a plan, or a second step
- If skip_count >= 2, output a 10-minute-or-smaller version
  (e.g. "carry the board to the desk and clamp it" not "solder the section")
- Works for any domain: code, soldering, woodwork, plant systems, admin
Return JSON: {"action": str, "est_minutes": int}"""

CAPTURE_PARSER = """Parse this end-of-session capture into JSON:
{"did": str, "decided_why": str|null, "state": str, "next": str|null,
 "blocked": str|null, "project_hint": str|null}
Preserve the user's specifics verbatim (part numbers, EC values, file names,
line numbers). Do not editorialize. If a field is absent, null."""

REVIEWER_RESURRECTOR = """Part 1 — Progress narrative: this person cannot form a felt sense of progress.
Manufacture it from the record. Concrete, past-tense, specific: what shipped,
what got unblocked, what state advanced. Under 150 words. No praise inflation.
Part 2 — For each dormant project (provided), one micro-action (<=10 min)
that keeps it minimally alive. One line each."""
