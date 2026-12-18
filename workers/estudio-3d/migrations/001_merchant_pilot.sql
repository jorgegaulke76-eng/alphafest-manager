CREATE TABLE IF NOT EXISTS studio_mp_merchant_pilot (
  application_id TEXT PRIMARY KEY REFERENCES studio_mp_merchant_config(application_id),
  user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE,
  plan TEXT NOT NULL CHECK(plan IN ('weekly', 'monthly', 'annual')),
  expires_at INTEGER NOT NULL,
  enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0, 1))
);
