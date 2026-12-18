-- Venda única. Não concede o acesso Studio irrestrito.
CREATE TABLE IF NOT EXISTS studio_mp_project_config (
 id INTEGER PRIMARY KEY CHECK(id=1),
 checkout_enabled INTEGER NOT NULL DEFAULT 0 CHECK(checkout_enabled IN(0,1))
);
INSERT OR IGNORE INTO studio_mp_project_config(id) VALUES(1);
CREATE TABLE IF NOT EXISTS studio_mp_project_orders (
 reference TEXT PRIMARY KEY,
 user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE,
 project_id TEXT NOT NULL CHECK(length(project_id)=36),
 artwork_hash TEXT NOT NULL CHECK(length(artwork_hash)=64),
 plan TEXT NOT NULL CHECK(plan='project'),
 expected_amount_cents INTEGER NOT NULL CHECK(expected_amount_cents=990),
 seller_id TEXT NOT NULL, application_id TEXT NOT NULL,
 provider_order_id TEXT UNIQUE, provider_payment_id TEXT UNIQUE,
 created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('pending','created','review','cancelled','approved','revoked')),
 starts_at INTEGER, ends_at INTEGER, verified_at INTEGER,
 CHECK(status!='approved' OR (provider_payment_id IS NOT NULL AND provider_order_id IS NOT NULL
  AND verified_at IS NOT NULL AND starts_at IS NOT NULL AND ends_at IS NOT NULL AND ends_at=starts_at+86400))
);
CREATE INDEX IF NOT EXISTS studio_mp_project_owner ON studio_mp_project_orders(user_id,status,ends_at);
CREATE UNIQUE INDEX IF NOT EXISTS studio_mp_project_pending ON studio_mp_project_orders(user_id) WHERE status IN ('pending','created','review');
CREATE VIEW IF NOT EXISTS studio_mp_project_access AS
 SELECT o.user_id,o.project_id,o.artwork_hash,o.starts_at,o.ends_at FROM studio_mp_project_orders o
 JOIN studio_mp_merchant_config m ON m.application_id=o.application_id AND m.seller_id=o.seller_id
 JOIN studio_mp_config c ON c.id=1 AND c.access_enabled=1
 WHERE o.status='approved' AND o.expected_amount_cents=990 AND o.plan='project'
 AND o.application_id='3748340846476421' AND o.seller_id='188552618'
 AND o.verified_at IS NOT NULL AND o.starts_at<=unixepoch('now') AND o.ends_at>unixepoch('now')
 AND o.ends_at=o.starts_at+86400;
