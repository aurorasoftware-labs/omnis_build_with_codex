PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, source TEXT NOT NULL,
    repository TEXT NOT NULL, branch TEXT NOT NULL,
    description TEXT NOT NULL, expected TEXT NOT NULL,
    state TEXT NOT NULL, error TEXT,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS runs_state_created ON runs(state, created_at);
CREATE TABLE IF NOT EXISTS workflow_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id),
    state TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_run_id ON workflow_events(run_id,id);
CREATE TABLE IF NOT EXISTS artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id), kind TEXT NOT NULL,
    payload TEXT NOT NULL, sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
    UNIQUE(run_id, kind)
);
CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY, run_id TEXT NOT NULL UNIQUE REFERENCES runs(id),
    plan_hash TEXT NOT NULL, created_at TEXT NOT NULL, publication_policy_hash TEXT
);
CREATE TABLE IF NOT EXISTS model_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id), stage TEXT NOT NULL,
    model TEXT NOT NULL, input_tokens INTEGER, output_tokens INTEGER,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_executions (
    id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), stage TEXT NOT NULL,
    status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, error TEXT,
    prompt_version TEXT NOT NULL DEFAULT '2'
);
CREATE TABLE IF NOT EXISTS integrations (
    owner_uid TEXT NOT NULL, provider TEXT NOT NULL, encrypted_token TEXT NOT NULL,
    account_login TEXT NOT NULL, created_at TEXT NOT NULL,
    PRIMARY KEY(owner_uid,provider)
);
CREATE TABLE IF NOT EXISTS preferences (
    owner_uid TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS release_approvals (
    id TEXT PRIMARY KEY, run_id TEXT NOT NULL UNIQUE REFERENCES runs(id),
    proof_hash TEXT NOT NULL, action TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS accounts (
    uid TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY, owner_uid TEXT NOT NULL REFERENCES accounts(uid),
    expires_at REAL NOT NULL, created_at TEXT NOT NULL
);
