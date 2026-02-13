-- 001_init.sql
-- (schema_migrations table is created by code, but harmless if you prefer it here too)
CREATE TABLE IF NOT EXISTS app_health (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  status TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

INSERT OR IGNORE INTO app_health (id, status) VALUES (1, 'ok');
