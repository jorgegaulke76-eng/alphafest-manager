"""HF142: nunca classificar backup antigo como protecao comprovada."""
import copy
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock
from backup.backup_status_hf142 import situacao_protecao_hf142
from backup.backup_status_ui_hf142 import mostrar_situacao_protecao_hf142

AGORA = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
ANTIGO = "2026-09-09T01:21:47+00:00"
RECENTE = (AGORA - timedelta(hours=5)).isoformat()
SHA = "a" * 64


class TestHF142(unittest.TestCase):
    def test_antigo_atrasado_nao_verde(self):
        cfg = {"ativo": True, "ultimo_backup_em": ANTIGO}
        indice = [{"criado_em": ANTIGO, "sha256": SHA}]
        antes = copy.deepcopy((cfg, indice))
        res = situacao_protecao_hf142(cfg, indice, agora=AGORA)
        self.assertEqual(res["estado"], "atrasado")
        self.assertEqual(res["nivel"], "error")
        self.assertFalse(res["restauracao_comprovada"])
        self.assertFalse(res["integridade_comprovada"])
        self.assertEqual((cfg, indice), antes)

    def test_recente_ainda_nao_comprova_restauracao(self):
        res = situacao_protecao_hf142(
            {"ativo": True, "ultimo_backup_em": RECENTE},
            [{"criado_em": RECENTE, "sha256": SHA}], agora=AGORA
        )
        self.assertEqual(res["nivel"], "info")
        self.assertFalse(res["restauracao_comprovada"])

    def test_hf151_backup_recente_sem_assinatura_gera_alerta(self):
        res = situacao_protecao_hf142(
            {"ativo": True, "ultimo_backup_em": RECENTE},
            [{"criado_em": RECENTE}], agora=AGORA
        )
        self.assertEqual(res["nivel"], "warning")
        self.assertFalse(res["integridade_comprovada"])

    def test_hf151_backup_recente_com_data_divergente_gera_alerta(self):
        antigo = (AGORA - timedelta(days=20)).isoformat()
        res = situacao_protecao_hf142(
            {"ativo": True, "ultimo_backup_em": antigo},
            [{"criado_em": RECENTE, "sha256": SHA}], agora=AGORA
        )
        self.assertEqual(res["nivel"], "warning")
        self.assertFalse(res["restauracao_comprovada"])

    def test_hf151_data_futura_na_configuracao_gera_alerta(self):
        futuro = (AGORA + timedelta(days=1)).isoformat()
        res = situacao_protecao_hf142(
            {"ativo": True, "ultimo_backup_em": futuro},
            [{"criado_em": RECENTE, "sha256": SHA}], agora=AGORA
        )
        self.assertEqual(res["nivel"], "warning")

    def test_sem_registro_e_agendamento_inativo(self):
        self.assertEqual(situacao_protecao_hf142({"ativo": True}, [], agora=AGORA)["nivel"], "warning")
        self.assertEqual(situacao_protecao_hf142(
            {"ativo": False}, [{"criado_em": RECENTE, "sha256": SHA}], agora=AGORA
        )["nivel"], "warning")

    def test_ui_exibe_alerta_sem_acionar_backup(self):
        st = MagicMock()
        res = mostrar_situacao_protecao_hf142(
            st, {"ativo": True, "ultimo_backup_em": ANTIGO},
            [{"criado_em": ANTIGO, "sha256": SHA}], agora=AGORA
        )
        self.assertEqual(res["nivel"], "error")
        st.error.assert_called_once()
        st.success.assert_not_called()
        st.button.assert_not_called()


if __name__ == "__main__":
    unittest.main()
