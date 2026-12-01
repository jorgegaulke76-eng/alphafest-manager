-- HF159/HF160 — replay de ACLs de segurança após reconstrução do Supabase.
-- NÃO executado automaticamente: validado em produção em 01/12/2026.
-- Preserve privilégios operacionais (SELECT/INSERT/UPDATE/DELETE) e service_role.
-- Não criar políticas permissivas para app_data (RLS ativo sem policy).
BEGIN;
REVOKE TRUNCATE, TRIGGER, REFERENCES ON TABLE public.app_data FROM anon, authenticated;
REVOKE TRUNCATE, TRIGGER, REFERENCES ON TABLE public.site_metrics_events FROM anon, authenticated;
COMMIT;

-- Conferência SOMENTE LEITURA depois da reconstrução:
SELECT rolname,
    has_table_privilege(rolname, 'public.app_data', 'TRUNCATE') AS app_truncate,
    has_table_privilege(rolname, 'public.app_data', 'TRIGGER') AS app_trigger,
    has_table_privilege(rolname, 'public.app_data', 'REFERENCES') AS app_references,
    has_table_privilege(rolname, 'public.site_metrics_events', 'TRUNCATE') AS metrics_truncate,
    has_table_privilege(rolname, 'public.site_metrics_events', 'TRIGGER') AS metrics_trigger,
    has_table_privilege(rolname, 'public.site_metrics_events', 'REFERENCES') AS metrics_references
FROM pg_roles
WHERE rolname IN ('anon', 'authenticated', 'service_role')
ORDER BY rolname;
