-- HF162: consultas agregadas SOMENTE LEITURA.
-- Reexecutar sob supervisão. Não retorna dados de clientes.
SELECT
    (SELECT count(*) FROM public.app_data) AS documentos,
    (SELECT count(*) FROM public.site_metrics_events) AS eventos,
    (SELECT max(created_at) FROM public.site_metrics_events) AS ultimo_evento;
SELECT r.rolname,
    has_table_privilege(r.rolname, 'public.app_data', 'SELECT') AS app_select,
    has_table_privilege(r.rolname, 'public.app_data', 'TRUNCATE') AS app_truncate,
    has_table_privilege(r.rolname, 'public.site_metrics_events', 'INSERT') AS metricas_insert,
    has_table_privilege(r.rolname, 'public.site_metrics_events', 'SELECT') AS metricas_select,
    has_table_privilege(r.rolname, 'public.site_metrics_events', 'TRUNCATE') AS metricas_truncate
FROM pg_roles r WHERE r.rolname IN ('anon', 'authenticated', 'service_role')
ORDER BY r.rolname;
