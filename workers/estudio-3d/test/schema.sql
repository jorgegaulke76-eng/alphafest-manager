CREATE TABLE studio_users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE COLLATE NOCASE, email_verified_at TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, display_name TEXT, password_hash TEXT, password_salt TEXT, password_iterations INTEGER, password_changed_at TEXT, last_login_at TEXT, stripe_customer_id TEXT);

CREATE TABLE studio_checkout_sessions (
 session_id TEXT PRIMARY KEY,
 user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE,
 customer_id TEXT NOT NULL,
 plan_code TEXT NOT NULL CHECK (plan_code IN ('weekly','monthly','annual')),
 stripe_price_id TEXT NOT NULL,
 mode TEXT NOT NULL CHECK (mode IN ('payment','subscription')),
 payment_status TEXT NOT NULL DEFAULT 'unpaid',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 completed_at TEXT
);

CREATE TABLE studio_entitlements (user_id TEXT PRIMARY KEY REFERENCES studio_users(id) ON DELETE CASCADE, access_level TEXT NOT NULL DEFAULT 'free' CHECK(access_level IN ('free','studio','lifetime')), granted_by TEXT NOT NULL DEFAULT 'system', granted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, revoked_at TEXT);

CREATE TABLE studio_subscriptions (stripe_subscription_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES studio_users(id), stripe_customer_id TEXT NOT NULL, stripe_price_id TEXT NOT NULL, status TEXT NOT NULL, current_period_end TEXT, cancel_at_period_end INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_price_map (plan_code TEXT PRIMARY KEY CHECK(plan_code IN ('monthly','annual')), stripe_price_id TEXT NOT NULL UNIQUE, active INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_sessions (session_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE, expires_at INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, password_recovery_until INTEGER);

CREATE TABLE studio_billing_config (id INTEGER PRIMARY KEY CHECK(id=1), portal_configuration_id TEXT, stripe_account_id TEXT NOT NULL, checkout_enabled INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_weekly_price (id INTEGER PRIMARY KEY CHECK (id=1), stripe_price_id TEXT UNIQUE, active INTEGER NOT NULL DEFAULT 0, price_cents INTEGER NOT NULL DEFAULT 1490, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_weekly_passes (
 checkout_session_id TEXT PRIMARY KEY REFERENCES studio_checkout_sessions(session_id),
 user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE,
 payment_intent_id TEXT UNIQUE,
 stripe_customer_id TEXT NOT NULL,
 stripe_price_id TEXT NOT NULL,
 status TEXT NOT NULL CHECK (status IN ('active','revoked','refunded','disputed')),
 activated_at INTEGER NOT NULL,
 expires_at INTEGER NOT NULL,
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE studio_mp_payments (provider_payment_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE, plan TEXT NOT NULL CHECK(plan IN ('weekly','monthly','annual')), amount_cents INTEGER NOT NULL CHECK((plan='weekly' AND amount_cents=1490) OR (plan='monthly' AND amount_cents=3990) OR (plan='annual' AND amount_cents=39900)), currency TEXT NOT NULL DEFAULT 'BRL' CHECK(currency='BRL'), provider_status TEXT NOT NULL, live_mode INTEGER NOT NULL DEFAULT 0 CHECK(live_mode IN (0,1)), verified_at TEXT, refunded_at TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_mp_subscriptions (provider_subscription_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE, plan TEXT NOT NULL CHECK(plan IN ('monthly','annual')), provider_status TEXT NOT NULL, current_period_end TEXT, cancel_at_period_end INTEGER NOT NULL DEFAULT 0 CHECK(cancel_at_period_end IN (0,1)), live_mode INTEGER NOT NULL DEFAULT 0 CHECK(live_mode IN (0,1)), updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_mp_weekly_access (provider_payment_id TEXT PRIMARY KEY REFERENCES studio_mp_payments(provider_payment_id), user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE, activated_at INTEGER NOT NULL, expires_at INTEGER NOT NULL CHECK(expires_at=activated_at+604800), status TEXT NOT NULL CHECK(status IN ('active','revoked','refunded','disputed')), updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_mp_webhook_events (event_key TEXT PRIMARY KEY, event_type TEXT NOT NULL, provider_resource_id TEXT NOT NULL, processing_status TEXT NOT NULL CHECK(processing_status IN ('received','verified','applied','ignored','review','failed')), received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, processed_at TEXT);

CREATE TABLE studio_mp_config (
  id INTEGER PRIMARY KEY CHECK(id=1),
  checkout_enabled INTEGER NOT NULL DEFAULT 0 CHECK(checkout_enabled IN (0,1)),
  access_enabled INTEGER NOT NULL DEFAULT 0 CHECK(access_enabled IN (0,1)),
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE studio_mp_checkout_intents (
  reference TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE,
  plan TEXT NOT NULL CHECK(plan IN ('weekly','monthly','annual')),
  expected_amount_cents INTEGER NOT NULL CHECK((plan='weekly' AND expected_amount_cents=1490) OR (plan='monthly' AND expected_amount_cents=3990) OR (plan='annual' AND expected_amount_cents=39900)),
  seller_id TEXT NOT NULL,
  application_id TEXT NOT NULL,
  provider_order_id TEXT UNIQUE,
  provider_subscription_id TEXT UNIQUE,
  created_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL CHECK(expires_at>created_at),
  status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','created','cancelled','completed','review')),
  CHECK((plan='weekly' AND provider_subscription_id IS NULL) OR (plan IN ('monthly','annual') AND provider_order_id IS NULL))
);

CREATE TABLE studio_mp_paid_periods (
  provider_payment_id TEXT PRIMARY KEY REFERENCES studio_mp_payments(provider_payment_id),
  reference TEXT NOT NULL REFERENCES studio_mp_checkout_intents(reference),
  provider_invoice_id TEXT UNIQUE,
  starts_at INTEGER NOT NULL,
  ends_at INTEGER NOT NULL CHECK(ends_at>starts_at),
  revoked_at INTEGER,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX studio_mp_paid_periods_ref_idx ON studio_mp_paid_periods(reference);

CREATE VIEW studio_mp_valid_access AS
SELECT p.user_id,p.plan,p.provider_payment_id,a.ends_at
FROM studio_mp_paid_periods a
JOIN studio_mp_payments p ON p.provider_payment_id=a.provider_payment_id
JOIN studio_mp_checkout_intents i ON i.reference=a.reference AND i.user_id=p.user_id AND i.plan=p.plan AND i.expected_amount_cents=p.amount_cents
JOIN studio_mp_config c ON c.id=1 AND c.access_enabled=1
LEFT JOIN studio_mp_subscriptions s ON s.provider_subscription_id=i.provider_subscription_id
WHERE p.live_mode=1 AND p.provider_status='approved' AND p.verified_at IS NOT NULL AND p.refunded_at IS NULL
  AND p.currency='BRL' AND a.revoked_at IS NULL AND a.starts_at<=unixepoch('now') AND a.ends_at>unixepoch('now')
  AND i.status IN ('created','completed')
  AND (
    (p.plan='weekly' AND i.provider_order_id IS NOT NULL AND a.provider_invoice_id IS NULL AND a.ends_at=a.starts_at+604800)
    OR (p.plan IN ('monthly','annual') AND a.provider_invoice_id IS NOT NULL AND s.live_mode=1 AND s.user_id=p.user_id AND s.plan=p.plan AND s.provider_status IN ('authorized','paused','cancelled') AND unixepoch(s.current_period_end)>=a.ends_at)
  );

CREATE TABLE studio_mp_payment_links (
 provider_payment_id TEXT PRIMARY KEY REFERENCES studio_mp_payments(provider_payment_id),
 reference TEXT NOT NULL REFERENCES studio_mp_checkout_intents(reference),
 provider_invoice_id TEXT,
 provider_updated_at INTEGER NOT NULL,
 terminal INTEGER NOT NULL DEFAULT 0 CHECK(terminal IN (0,1)),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX studio_mp_payment_links_by_ref ON studio_mp_payment_links(reference);

CREATE TABLE studio_mp_pilot (id INTEGER PRIMARY KEY CHECK(id=1),user_id TEXT NOT NULL UNIQUE REFERENCES studio_users(id) ON DELETE CASCADE,expires_at INTEGER NOT NULL,enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_mp_merchant_config (
 application_id TEXT PRIMARY KEY,
 seller_id TEXT NOT NULL UNIQUE,
 checkout_enabled INTEGER NOT NULL DEFAULT 0 CHECK(checkout_enabled IN (0,1)),
 settlement_enabled INTEGER NOT NULL DEFAULT 0 CHECK(settlement_enabled IN (0,1)),
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CHECK(checkout_enabled<=settlement_enabled)
);

CREATE TABLE studio_admins(user_id TEXT PRIMARY KEY REFERENCES studio_users(id) ON DELETE CASCADE,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_mail_daily(day TEXT PRIMARY KEY, attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts>=0));

CREATE TABLE studio_export_rate(day TEXT NOT NULL,user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE,total INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,user_id));

CREATE TABLE studio_export_deliveries(day TEXT NOT NULL,format TEXT NOT NULL CHECK(format IN ('stl','zip')),total INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,format));

CREATE TABLE studio_form_nonces (token_hash TEXT PRIMARY KEY, client_hash TEXT NOT NULL, expires_at INTEGER NOT NULL, used_at INTEGER);

CREATE TABLE studio_usage_daily(day TEXT NOT NULL,event_type TEXT NOT NULL CHECK(event_type IN ('studio_visit','help_visit')),total INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,event_type));

CREATE TABLE studio_questions(id TEXT PRIMARY KEY,topic TEXT NOT NULL,name TEXT NOT NULL,message TEXT NOT NULL,contact TEXT,status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','answered')),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,answered_at TEXT,answer_text TEXT);

CREATE TABLE studio_visit_segments(day TEXT NOT NULL, segment TEXT NOT NULL CHECK(segment IN ('free','paid','lifetime')),total INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,segment));

CREATE TABLE studio_daily_members(day TEXT NOT NULL,user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE,segment TEXT NOT NULL CHECK(segment IN ('free','paid','lifetime')),first_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(day,user_id));

CREATE TABLE studio_editor_actions(day TEXT NOT NULL,event_type TEXT NOT NULL CHECK(event_type IN ('generate_click','export_stl_click','export_zip_click')),segment TEXT NOT NULL CHECK(segment IN ('free','paid','lifetime')),total INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,event_type,segment));

CREATE TABLE studio_qa_checks(id TEXT PRIMARY KEY,title TEXT NOT NULL,area TEXT NOT NULL CHECK(area IN ('acesso','exportacao','pagamento','reembolso','cadastro','seguranca','suporte')),environment TEXT NOT NULL CHECK(environment IN ('sandbox','producao')),result TEXT NOT NULL CHECK(result IN ('aprovado','falhou','pendente')),notes TEXT,source TEXT NOT NULL DEFAULT 'manual' CHECK(source IN ('manual','historico')),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_auth_attempts (subject_hash TEXT NOT NULL, window_start INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(subject_hash,window_start));

CREATE TABLE studio_email_codes (id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE, code_hash TEXT NOT NULL, salt TEXT NOT NULL, expires_at INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, used_at INTEGER, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE studio_login_tokens (token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES studio_users(id) ON DELETE CASCADE, expires_at INTEGER NOT NULL, used_at INTEGER, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, purpose TEXT NOT NULL DEFAULT 'login');
