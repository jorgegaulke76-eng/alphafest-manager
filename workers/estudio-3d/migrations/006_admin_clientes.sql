-- Private administrative monitoring. No changes to payments, accounts or access grants.
CREATE TABLE IF NOT EXISTS studio_admin_alert_config (
 id INTEGER PRIMARY KEY CHECK(id=1),
 recipient TEXT NOT NULL,
 start_s INTEGER NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN(0,1))
);
CREATE TABLE IF NOT EXISTS studio_admin_alert_outbox (
 event_key TEXT PRIMARY KEY,
 kind TEXT NOT NULL CHECK(kind IN('signup','payment','renewal','cancel')),
 user_id TEXT NOT NULL,
 plan TEXT,
 amount_cents INTEGER,
 event_s INTEGER NOT NULL,
 source TEXT,
 subject TEXT,
 body TEXT,
 recipient TEXT,
 state TEXT NOT NULL DEFAULT 'queued' CHECK(state IN('queued','sending','sent','failed')),
 attempts INTEGER NOT NULL DEFAULT 0,
 first_send_s INTEGER,
 next_s INTEGER NOT NULL DEFAULT 0,
 lease_s INTEGER NOT NULL DEFAULT 0,
 sent_s INTEGER
);
CREATE INDEX IF NOT EXISTS studio_admin_alert_pending ON studio_admin_alert_outbox(state,next_s,event_s);

-- Same production receipt requirements as the commercial reports, with a stable payment ID.
CREATE VIEW IF NOT EXISTS studio_admin_paid_receipts AS
 SELECT 'mp:'||p.provider_payment_id AS event_key,i.user_id,i.plan,
   unixepoch(p.verified_at) AS event_s,p.amount_cents,
   CASE WHEN i.plan IN ('monthly','annual') AND EXISTS(
     SELECT 1 FROM studio_mp_paid_periods prev JOIN studio_mp_payments pp ON pp.provider_payment_id=prev.provider_payment_id
      WHERE prev.reference=a.reference AND pp.live_mode=1 AND pp.verified_at IS NOT NULL AND pp.plan=i.plan AND pp.user_id=i.user_id
      AND (prev.starts_at,prev.provider_payment_id)<(a.starts_at,a.provider_payment_id)
   ) THEN 'renewal' ELSE 'payment' END AS kind,i.reference
 FROM studio_mp_paid_periods a
 JOIN studio_mp_payments p USING(provider_payment_id)
 JOIN studio_mp_payment_links l ON l.reference=a.reference AND l.provider_payment_id=p.provider_payment_id
   AND l.provider_invoice_id IS a.provider_invoice_id AND l.terminal=0
 JOIN studio_mp_checkout_intents i ON i.reference=a.reference AND i.user_id=p.user_id
   AND i.plan=p.plan AND i.expected_amount_cents=p.amount_cents
 JOIN studio_report_orders o ON o.reference=i.reference AND o.plan=i.plan
 WHERE p.live_mode=1 AND p.currency='BRL' AND p.provider_status='approved' AND p.verified_at IS NOT NULL
   AND p.refunded_at IS NULL AND a.revoked_at IS NULL AND a.ends_at>a.starts_at
 UNION ALL
 SELECT 'project:'||a.reference,a.user_id,a.plan,a.verified_at,a.expected_amount_cents,'payment',a.reference
 FROM studio_mp_project_orders a JOIN studio_report_orders o ON o.reference=a.reference AND o.plan=a.plan
 WHERE a.status='approved' AND a.verified_at IS NOT NULL AND a.expected_amount_cents=990
   AND a.ends_at=a.starts_at+86400 AND a.provider_order_id GLOB 'ORD????????*'
   AND a.provider_order_id NOT LIKE 'ORDTST%' AND length(a.provider_payment_id)>0 AND a.provider_payment_id NOT LIKE 'PAYTST%';

CREATE VIEW IF NOT EXISTS studio_admin_alert_events AS
 SELECT 'signup:'||u.id AS event_key,'signup' AS kind,u.id AS user_id,NULL AS plan,NULL AS amount_cents,
   unixepoch(u.email_verified_at) AS event_s,coalesce(l.source,'unknown') AS source
 FROM studio_users u LEFT JOIN studio_metrics_links l ON l.kind='signup' AND l.reference=u.id
 WHERE u.email_verified_at IS NOT NULL
   AND NOT EXISTS(SELECT 1 FROM studio_admins a WHERE a.user_id=u.id)
 UNION ALL
 SELECT r.event_key,r.kind,r.user_id,r.plan,r.amount_cents,r.event_s,coalesce(l.source,'unknown')
 FROM studio_admin_paid_receipts r LEFT JOIN studio_metrics_links l ON l.kind='checkout' AND l.reference=r.reference
 UNION ALL
 SELECT 'cancel:'||s.provider_subscription_id,'cancel',s.user_id,s.plan,NULL,
   unixepoch(s.updated_at),coalesce(l.source,'unknown')
 FROM studio_mp_subscriptions s JOIN studio_mp_checkout_intents i
   ON i.provider_subscription_id=s.provider_subscription_id AND i.user_id=s.user_id AND i.plan=s.plan
 JOIN studio_report_orders o ON o.reference=i.reference AND o.plan=i.plan
 LEFT JOIN studio_metrics_links l ON l.kind='checkout' AND l.reference=i.reference
 WHERE s.live_mode=1 AND s.provider_status='cancelled' AND s.cancel_at_period_end=1
 AND EXISTS(SELECT 1 FROM studio_mp_paid_periods p JOIN studio_mp_payments pay USING(provider_payment_id)
   WHERE p.reference=i.reference AND pay.live_mode=1 AND pay.verified_at IS NOT NULL AND pay.user_id=i.user_id AND pay.plan=i.plan);
