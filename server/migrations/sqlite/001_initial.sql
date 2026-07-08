-- SQLite Initial Schema Migration

CREATE TABLE IF NOT EXISTS projects (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    api_key     TEXT NOT NULL UNIQUE,
    created_at  TEXT DEFAULT (datetime('now')),
    settings    TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS api_keys (
    id          TEXT PRIMARY KEY,
    project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    key_hash    TEXT NOT NULL,
    name        TEXT,
    permissions TEXT DEFAULT 'write',
    created_at  TEXT DEFAULT (datetime('now')),
    last_used   TEXT
);

CREATE TABLE IF NOT EXISTS saved_filters (
    id          TEXT PRIMARY KEY,
    project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    filter_json TEXT NOT NULL,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS test_cases (
    id          TEXT PRIMARY KEY,
    project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    source_trace_id TEXT NOT NULL,
    name        TEXT NOT NULL,
    input_snapshot TEXT NOT NULL,
    expected_behavior TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

-- Seed a default project and placeholder key
INSERT OR IGNORE INTO projects (id, name, api_key) VALUES ('default', 'Default Project', 'al_pk_default_key');
INSERT OR IGNORE INTO api_keys (id, project_id, key_hash, name, permissions) 
VALUES ('default_key', 'default', '$2b$12$6G321iO6.PZ.fK7zZ/D6OOW0Y26mG4c7/5yL6m76kE94XqI1dKz9C', 'Default Key', 'admin');
