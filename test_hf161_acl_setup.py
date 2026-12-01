"""HF161: garantir revogacoes ACL em scripts de inicializacao sem executar SQL."""
from pathlib import Path
import unittest


class ACLSetupHF161(unittest.TestCase):
    def test_protecao_app_data_em_setup_e_hardening(self):
        expected = "revoke truncate, trigger, references on table public.app_data from anon, authenticated;"
        for arquivo in ("supabase_setup.sql", "supabase_hardening_zero_cost.sql"):
            sql = Path(arquivo).read_text(encoding="utf-8").lower()
            self.assertIn(expected, sql, arquivo)

    def test_protecao_metricas(self):
        sql = Path("SUPABASE_SITE_METRICS_HF52_1.sql").read_text(encoding="utf-8").lower()
        self.assertIn(
            "revoke truncate, trigger, references on table public.site_metrics_events from anon, authenticated;",
            sql,
        )
        self.assertIn("grant insert on table public.site_metrics_events to anon, authenticated;", sql)

    def test_nao_mudar_role_privilegiada(self):
        for arquivo in (
            "supabase_setup.sql",
            "supabase_hardening_zero_cost.sql",
            "SUPABASE_SITE_METRICS_HF52_1.sql",
        ):
            sql = Path(arquivo).read_text(encoding="utf-8").lower()
            self.assertNotIn("revoke truncate, trigger, references on table public.app_data from service_role", sql)
            self.assertNotIn("revoke truncate, trigger, references on table public.site_metrics_events from service_role", sql)


if __name__ == "__main__":
    unittest.main()
