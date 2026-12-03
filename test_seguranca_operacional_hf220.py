"""HF220: contract tests run entirely offline with fictitious input."""
import copy
import unittest
from unittest.mock import patch
from seguranca_operacional_hf220 import consolidar_seguranca_hf220


class PainelSegurancaHF220(unittest.TestCase):
    def test_registro_recente_nao_garante_recuperacao(self):
        dados = {"backup_ok": True, "backup_idade_horas": 2, "supabase_ok": True}
        original = copy.deepcopy(dados)
        r = consolidar_seguranca_hf220(dados)
        self.assertEqual(r["itens"][1]["Situacao"], "Registro interno recente")
        self.assertFalse(r["recuperacao_comprovada"])
        self.assertFalse(r["backup_externo_verificado"])
        self.assertEqual(dados, original)

    def test_falha_e_ausencia_nao_viram_status_verde(self):
        for dados in (None, {}, [], {"backup_ok": "true", "supabase_ok": "true"},
                      {"backup_ok": True, "backup_idade_horas": float("nan")},
                      {"backup_ok": True, "backup_idade_horas": -5}):
            r = consolidar_seguranca_hf220(dados)
            self.assertEqual(r["itens"][1]["Situacao"], "Nao verificado")
            self.assertNotIn("comprovada", r["itens"][1]["Situacao"].lower())

    def test_falha_integridade_tem_prioridade(self):
        r = consolidar_seguranca_hf220({"integridade_ok": False, "backup_ok": True, "backup_idade_horas": 1})
        self.assertIn("Atencao imediata", r["prioridade"])

    def test_nunca_exibe_dados_brutos_ou_segredos(self):
        token = "Authorization: Bearer segredo-sintetico"
        r = consolidar_seguranca_hf220({"problemas": [token], "erro": token, "backup_ok": False})
        self.assertNotIn(token, str(r))
        self.assertFalse(r["dados_alterados"])

    def test_sem_rede_sem_efeitos(self):
        with patch("socket.create_connection", side_effect=AssertionError("rede")):
            consolidar_seguranca_hf220({"backup_ok": True, "backup_idade_horas": 5})

    def test_tela_integrada(self):
        from pathlib import Path
        texto = Path("system_health_ui.py").read_text(encoding="utf-8")
        self.assertIn("consolidar_seguranca_hf220(diag)", texto)
        self.assertIn('st.subheader("Seguranca operacional e backups — HF220")', texto)


if __name__ == "__main__":
    unittest.main()
