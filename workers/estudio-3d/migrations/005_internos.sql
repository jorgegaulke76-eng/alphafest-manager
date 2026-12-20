-- Somente eventos posteriores à ativação. Nenhum projeto, conta ou receita é reclassificado.
CREATE TABLE IF NOT EXISTS studio_internal_config (
 id INTEGER PRIMARY KEY CHECK(id=1), started_at INTEGER NOT NULL DEFAULT(unixepoch())
);
INSERT OR IGNORE INTO studio_internal_config(id) VALUES(1);
CREATE TABLE IF NOT EXISTS studio_internal_events (
 event_id TEXT PRIMARY KEY, at_s INTEGER NOT NULL DEFAULT(unixepoch()),
 visitor TEXT NOT NULL, source TEXT NOT NULL CHECK(source IN ('admin','test')),
 kind TEXT NOT NULL CHECK(kind IN ('open','engaged','generated')),
 project_key TEXT, CHECK((kind='generated')=(project_key IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS studio_internal_time ON studio_internal_events(at_s);
CREATE INDEX IF NOT EXISTS studio_internal_browser ON studio_internal_events(visitor,at_s DESC);
CREATE VIEW IF NOT EXISTS studio_metrics_internal AS
 WITH groups(segment) AS (VALUES('admin'),('test'))
 SELECT w.period,w.start_s,w.end_s,c.started_at,g.segment,
  count(DISTINCT CASE WHEN e.kind='open' THEN e.visitor END) AS visitors,
  count(*) FILTER(WHERE e.kind='open') AS views,
  count(DISTINCT CASE WHEN e.kind='engaged' THEN e.visitor END) AS engaged,
  count(DISTINCT e.project_key) AS projects,
  count(*) FILTER(WHERE e.kind='generated') AS generations
 FROM studio_metrics_windows w CROSS JOIN studio_internal_config c CROSS JOIN groups g
 LEFT JOIN studio_internal_events e ON e.at_s>=w.start_s AND e.at_s<w.end_s
  AND e.at_s>=c.started_at AND e.source=g.segment
 GROUP BY w.period,g.segment;
