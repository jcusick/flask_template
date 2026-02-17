-- 002_auth.sql

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT UNIQUE NOT NULL,
  display_name TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS auth_identities (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  provider TEXT NOT NULL,                 -- 'password', 'google', 'facebook'
  provider_user_id TEXT,                  -- e.g. google 'sub', facebook user id
  email TEXT,                             -- optional copy from provider
  password_hash TEXT,                     -- used when provider='password'
  created_at TEXT NOT NULL DEFAULT (datetime('now')),

  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Ensure one password identity per user (simple constraint for now)
CREATE UNIQUE INDEX IF NOT EXISTS idx_auth_password_user
ON auth_identities(user_id)
WHERE provider = 'password';

-- Ensure OAuth identities are unique per provider
CREATE UNIQUE INDEX IF NOT EXISTS idx_auth_provider_user
ON auth_identities(provider, provider_user_id)
WHERE provider_user_id IS NOT NULL;

-- Optional: ensure you don't create two 'password' identities with same email
CREATE UNIQUE INDEX IF NOT EXISTS idx_auth_password_email
ON auth_identities(provider, email)
WHERE provider = 'password' AND email IS NOT NULL;
