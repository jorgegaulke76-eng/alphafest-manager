"""HF160 — garante que SQL de replay não concede permissões perigosas."""
from pathlib import Path
import unittest


class ACLReplayHF160(unittest.TestCase):
    def test_sem_grants_nem_autorizacao_ampla(self):
        sql = Path("HF160_ACL_REPLAY.sql").read_text(encoding="utf-8").lower()
        self.assertNotIn("grant ", sql)
        self.assertNotIn("disable row level security", sql)
        self.assertNotIn("drop table", sql)

    def test_revogacoes_explicitas_ambas_tabelas(self):
        sql = Path("HF160_ACL_REPLAY.sql").read_text(encoding="utf-8").lower()
        for tabela in ("public.app_data", "public.site_metrics_events"):
            self.assertIn(
                "revoke truncate, trigger, references on table "
                + tabela + " from anon, authenticated;", sql)
        self.assertNotIn("from service_role", sql)

    def test_consultas_pos_operacao(self):
        sql = Path("HF160_ACL_REPLAY.sql").read_text(encoding="utf-8").lower()
        self.assertIn("has_table_privilege(", sql)
        self.assertIn("order by rolname", sql)


if __name__ == "__main__":
    unittest.main()
