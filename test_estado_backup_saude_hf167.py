"""HF167: rótulo de saúde não declara backup recuperável sem evidência."""
import copy
import unittest
from pathlib import Path
from backup.estado_backup_saude_hf167 import estado_backup_saude_hf167


class BackupSaudeHF167(unittest.TestCase):
    def test_registro_recente_nunca_verde_ou_recuperacao_comprovada(self):
        dados = {"backup_ok": True, "backup_idade_horas": 2.5}
        antes = copy.deepcopy(dados)
        r = estado_backup_saude_hf167(dados)
        self.assertIn("Registro recente", r["rotulo"])
        self.assertNotIn("🟢", r["rotulo"])
        self.assertIn("não foram comprovadas", r["descricao"])
        self.assertEqual(dados, antes)

    def test_registro_antigo_avisa(self):
        r = estado_backup_saude_hf167({"backup_ok": False, "backup_idade_horas": 1000})
        self.assertIn("Verificar", r["rotulo"])
        self.assertNotIn("🟢", r["rotulo"])

    def test_sem_registro_ou_diagnostico(self):
        for dados in (None, {}, {"backup_ok": False, "backup_idade_horas": None}):
            r = estado_backup_saude_hf167(dados)
            self.assertNotIn("🟢", r["rotulo"])

    def test_nao_aceita_flag_textual_como_true(self):
        r = estado_backup_saude_hf167({"backup_ok": "true"})
        self.assertIn("Indisponível", r["rotulo"])

    def test_hf252_rejeita_indicador_recente_com_idade_inconsistente(self):
        for idade in (None, -1, float("nan"), float("inf"), float("-inf"), 31, 1000, True, "2"):
            resultado = estado_backup_saude_hf167({
                "backup_ok": True, "backup_idade_horas": idade,
            })
            self.assertNotIn("Registro recente", resultado["rotulo"])
            self.assertNotIn("🟢", resultado["rotulo"])
        valido = estado_backup_saude_hf167({
            "backup_ok": True, "backup_idade_horas": 30,
        })
        self.assertIn("Registro recente", valido["rotulo"])

    def test_hf252_tela_avisa_que_ha_dependencia_de_sessao(self):
        tela = Path("system_health_ui.py").read_text(encoding="utf-8")
        self.assertIn("depende de uma execução do Manager", tela)
        self.assertIn("não é tarefa independente", tela)

    def test_tela_usa_rotulo_conservador(self):
        texto = Path("system_health_ui.py").read_text(encoding="utf-8")
        self.assertIn('estado_backup_saude_hf167(diag)', texto)
        self.assertIn('d3.metric("Backup interno", backup_hf167["rotulo"])', texto)
        self.assertNotIn('"🟢 Atual" if diag["backup_ok"]', texto)


if __name__ == "__main__":
    unittest.main()
