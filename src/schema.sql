PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    telegram_id INTEGER UNIQUE NOT NULL,
    api_key_enc BLOB NOT NULL,
    tz TEXT DEFAULT 'Africa/Nairobi',
    interrupt_time TEXT DEFAULT '07:30',
    review_day INTEGER DEFAULT 6,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    name TEXT NOT NULL,
    status TEXT CHECK(status IN ('active','dormant','archived')) DEFAULT 'active',
    last_touched TEXT,
    UNIQUE(user_id, name)
);

CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    project_id INTEGER REFERENCES projects(id),
    ts TEXT NOT NULL,
    type TEXT CHECK(type IN ('capture','decision','blocker','switch','kill')),
    content TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    project_id INTEGER REFERENCES projects(id),
    content TEXT NOT NULL,
    est_minutes INTEGER DEFAULT 40,
    status TEXT CHECK(status IN ('queued','offered','active','done','skipped')) DEFAULT 'queued',
    skip_count INTEGER DEFAULT 0,
    offered_at TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    project_id INTEGER REFERENCES projects(id),
    action_id INTEGER REFERENCES actions(id),
    started_at TEXT,
    ends_at TEXT,
    state TEXT CHECK(state IN ('open','awaiting_capture','closed'))
);
