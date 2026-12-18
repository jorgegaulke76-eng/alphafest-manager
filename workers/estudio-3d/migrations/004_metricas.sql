CREATE TABLE IF NOT EXISTS studio_metrics_config (
 id INTEGER PRIMARY KEY CHECK(id=1), started_at INTEGER NOT NULL DEFAULT(unixepoch())
);
INSERT OR IGNORE INTO studio_metrics_config(id) VALUES(1);

CREATE TABLE IF NOT EXISTS studio_traffic_events (
 event_id TEXT PRIMARY KEY, at_s INTEGER NOT NULL DEFAULT(unixepoch()),
 visitor TEXT NOT NULL, source TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN('open','engaged','generated')),
 project_key TEXT,
 CHECK((kind='generated')=(project_key IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS studio_event_time ON studio_traffic_events(at_s);
CREATE INDEX IF NOT EXISTS studio_event_browser ON studio_traffic_events(visitor,at_s DESC);
CREATE TABLE IF NOT EXISTS studio_metrics_links (
 kind TEXT NOT NULL CHECK(kind IN('signup','checkout')),
 reference TEXT NOT NULL, source TEXT NOT NULL, at_s INTEGER NOT NULL DEFAULT(unixepoch()),
 PRIMARY KEY(kind,reference)
);
CREATE INDEX IF NOT EXISTS studio_link_time ON studio_metrics_links(at_s);

-- O único Pix interno foi criado e pago antes da campanha. O histórico original fica intacto.
CREATE VIEW IF NOT EXISTS studio_report_orders AS
 SELECT i.reference,i.created_at,i.plan FROM studio_mp_checkout_intents i
 WHERE i.application_id='3748340846476421' AND i.seller_id='188552618'
 AND NOT (i.plan='weekly' AND i.created_at=1797619963 AND EXISTS(
   SELECT 1 FROM studio_mp_paid_periods a WHERE a.reference=i.reference AND a.starts_at=1797620128
 ))
 UNION ALL
 SELECT reference,created_at,plan FROM studio_mp_project_orders
 WHERE application_id='3748340846476421' AND seller_id='188552618' AND plan='project';

-- A verificação é registrada uma única vez. Uma renovação não converte o pedido novamente.
CREATE VIEW IF NOT EXISTS studio_report_receipts AS
 SELECT i.reference,i.plan,unixepoch(p.verified_at) AS at_s,p.amount_cents,
 CASE WHEN i.plan IN ('monthly','annual') AND EXISTS(
    SELECT 1 FROM studio_mp_paid_periods prev WHERE prev.reference=a.reference
    AND (prev.starts_at,prev.provider_payment_id)<(a.starts_at,a.provider_payment_id)
 ) THEN 'renewal' ELSE 'sale' END AS kind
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
 SELECT a.reference,a.plan,a.verified_at,a.expected_amount_cents,'sale'
 FROM studio_mp_project_orders a JOIN studio_report_orders o ON o.reference=a.reference AND o.plan=a.plan
 WHERE a.status='approved' AND a.verified_at IS NOT NULL AND a.expected_amount_cents=990
   AND a.ends_at=a.starts_at+86400 AND a.provider_order_id GLOB 'ORD????????*'
   AND a.provider_order_id NOT LIKE 'ORDTST%' AND length(a.provider_payment_id)>0 AND a.provider_payment_id NOT LIKE 'PAYTST%';

CREATE VIEW IF NOT EXISTS studio_report_events(at_s,kind,visitor,source,project_key,plan,amount_cents,paid_at) AS
 SELECT at_s,kind,visitor,source,project_key,NULL,0,NULL FROM studio_traffic_events
 UNION ALL
 SELECT unixepoch(u.created_at),'signup',NULL,coalesce(l.source,'unknown'),NULL,NULL,0,NULL
 FROM studio_users u LEFT JOIN studio_metrics_links l ON l.kind='signup' AND l.reference=u.id
 UNION ALL
 SELECT unixepoch(u.email_verified_at),'verified',NULL,coalesce(l.source,'unknown'),NULL,NULL,0,NULL
 FROM studio_users u LEFT JOIN studio_metrics_links l ON l.kind='signup' AND l.reference=u.id WHERE u.email_verified_at IS NOT NULL
 UNION ALL
 SELECT o.created_at,'checkout',NULL,coalesce(l.source,'unknown'),NULL,o.plan,0,
   (SELECT min(r.at_s) FROM studio_report_receipts r WHERE r.reference=o.reference AND r.plan=o.plan AND r.kind='sale')
 FROM studio_report_orders o LEFT JOIN studio_metrics_links l ON l.kind='checkout' AND l.reference=o.reference
 UNION ALL
 SELECT r.at_s,r.kind,NULL,coalesce(l.source,'unknown'),NULL,r.plan,r.amount_cents,NULL
 FROM studio_report_receipts r LEFT JOIN studio_metrics_links l ON l.kind='checkout' AND l.reference=r.reference;

-- Horário de Brasília (UTC-3). O fechamento diário é às 17h, fim exclusivo.
CREATE VIEW IF NOT EXISTS studio_metrics_windows AS
 WITH clock AS (SELECT unixepoch(date('now','-3 hours'),'+3 hours') AS day,
   unixepoch(date('now','-20 hours'),'+20 hours') AS closing,unixepoch()+1 AS until_s)
 , periods(period) AS (VALUES('today'),('yesterday'),('week'),('month'),('daily'),('launch'))
 SELECT period,CASE period
  WHEN 'today' THEN day WHEN 'yesterday' THEN day-86400
  WHEN 'week' THEN day-6*86400 WHEN 'month' THEN day-29*86400
  WHEN 'daily' THEN closing-86400 ELSE unixepoch('2026-12-18 20:23:00') END AS start_s,
 CASE period WHEN 'yesterday' THEN day WHEN 'daily' THEN closing ELSE until_s END AS end_s
 FROM clock CROSS JOIN periods
 WHERE period!='launch' OR until_s BETWEEN unixepoch('2026-12-18 20:23:00') AND unixepoch('2026-12-18 20:23:00')+30*86400;
CREATE VIEW IF NOT EXISTS studio_metrics_windowed AS
 SELECT w.*,c.started_at,e.* FROM studio_metrics_windows w CROSS JOIN studio_metrics_config c
 LEFT JOIN studio_report_events e ON e.at_s>=w.start_s AND e.at_s<w.end_s;

CREATE VIEW IF NOT EXISTS studio_metrics_totals AS
 SELECT period,start_s,end_s,started_at,
   count(DISTINCT CASE WHEN kind='open' THEN visitor END) AS visitors,
   count(*) FILTER(WHERE kind='open') AS views,
   count(DISTINCT CASE WHEN kind='engaged' THEN visitor END) AS engaged,
   count(DISTINCT project_key) AS projects,
   count(*) FILTER(WHERE kind='generated') AS generations,
   count(*) FILTER(WHERE kind='signup') AS signups,
   count(*) FILTER(WHERE kind='verified') AS verified,
   count(*) FILTER(WHERE kind='checkout') AS attempts,
   count(*) FILTER(WHERE kind='checkout' AND paid_at<end_s) AS converted,
   count(*) FILTER(WHERE kind='sale') AS sales,
   count(*) FILTER(WHERE kind='renewal') AS renewals,
   coalesce(sum(amount_cents),0) AS revenue_cents
 FROM studio_metrics_windowed
 GROUP BY period;

CREATE VIEW IF NOT EXISTS studio_metrics_sources AS
 SELECT period,start_s,end_s,started_at,source,
   count(DISTINCT CASE WHEN kind='open' THEN visitor END) AS visitors,
   count(*) FILTER(WHERE kind='open') AS views,
   count(DISTINCT CASE WHEN kind='engaged' THEN visitor END) AS engaged,
   count(DISTINCT project_key) AS projects,
   count(*) FILTER(WHERE kind='generated') AS generations,
   count(*) FILTER(WHERE kind='signup') AS signups,
   count(*) FILTER(WHERE kind='verified') AS verified,
   count(*) FILTER(WHERE kind='checkout') AS attempts,
   count(*) FILTER(WHERE kind='checkout' AND paid_at<end_s) AS converted,
   count(*) FILTER(WHERE kind='sale') AS sales,
   count(*) FILTER(WHERE kind='renewal') AS renewals,
   coalesce(sum(amount_cents),0) AS revenue_cents
 FROM studio_metrics_windowed WHERE source IS NOT NULL
 GROUP BY period,source;

CREATE VIEW IF NOT EXISTS studio_metrics_plans AS
 SELECT period,start_s,end_s,started_at,plan,
   count(*) FILTER(WHERE kind='checkout') AS attempts,
   count(*) FILTER(WHERE kind='checkout' AND paid_at<end_s) AS converted,
   count(*) FILTER(WHERE kind='sale') AS sales,
   count(*) FILTER(WHERE kind='renewal') AS renewals,
   coalesce(sum(amount_cents),0) AS revenue_cents
 FROM studio_metrics_windowed WHERE plan IS NOT NULL
 GROUP BY period,plan;

CREATE VIEW IF NOT EXISTS studio_metrics_trend AS
 SELECT period,date(at_s,'unixepoch','-3 hours') AS day,
   count(DISTINCT CASE WHEN kind='open' THEN visitor END) AS visitors,
   count(*) FILTER(WHERE kind='open') AS views,
   count(DISTINCT CASE WHEN kind='engaged' THEN visitor END) AS engaged,
   count(DISTINCT project_key) AS projects,
   count(*) FILTER(WHERE kind='generated') AS generations,
   count(*) FILTER(WHERE kind='signup') AS signups,
   count(*) FILTER(WHERE kind='verified') AS verified,
   count(*) FILTER(WHERE kind='checkout') AS attempts,
   count(*) FILTER(WHERE kind='checkout' AND paid_at<end_s) AS converted,
   count(*) FILTER(WHERE kind='sale') AS sales,
   count(*) FILTER(WHERE kind='renewal') AS renewals,
   coalesce(sum(amount_cents),0) AS revenue_cents
 FROM studio_metrics_windowed WHERE at_s IS NOT NULL
 GROUP BY period,day;
