"""HF162: testes offline dos contratos verificados sem escrita no banco."""
import copy
import unittest

from diagnostico_operacional_hf162 import diagnostico_operacional_hf162


EVIDENCIAS = {
    "app_rls": True,
    "metrics_rls": True,
    "app_auth_select": True,
    "app_anon_select": False,
    "metrics_anon_insert": True,
    "metrics_auth_insert": True,
    "metrics_anon_select": False,
    "metrics_auth_select": False,
    "app_auth_truncate": False,
    "metrics_anon_truncate": False,
    "metrics_auth_truncate": False,
    "documents": 45,
    "metrics_events": 1187,
}


class AuditoriaOperacionalHF162(unittest.TestCase):
    def test_contrato_de_permissoes_sem_simular_gravacao(self):
        original = copy.deepcopy(EVIDENCIAS)
        r = diagnostico_operacional_hf162(EVIDENCIAS)
        self.assertEqual(r["estado"], "contrato_de_acesso_conferido")
        self.assertFalse(r["gravacao_real_testada"])
        self.assertFalse(r["teste_ponta_a_ponta"])
        self.assertEqual(EVIDENCIAS, original)

    def test_acesso_anonimo_interno_invalido(self):
        payload = {**EVIDENCIAS, "app_anon_select": True}
        r = diagnostico_operacional_hf162(payload)
        self.assertEqual(r["estado"], "atencao")
        self.assertIn("app_anon_select", r["alertas"])

    def test_gravacao_publica_metricas_indisponivel(self):
        payload = {**EVIDENCIAS, "metrics_anon_insert": False}
        self.assertIn("metrics_anon_insert", diagnostico_operacional_hf162(payload)["alertas"])

    def test_truncate_reintroduzido_e_detectado(self):
        payload = {**EVIDENCIAS, "metrics_auth_truncate": True}
        self.assertIn("metrics_auth_truncate", diagnostico_operacional_hf162(payload)["alertas"])

    def test_falha_fechado_sem_evidencia(self):
        for payload in (None, {}, {"documents": True}, {**EVIDENCIAS, "documents": -1}):
            self.assertNotEqual(diagnostico_operacional_hf162(payload)["estado"], "contrato_de_acesso_conferido")

    def test_contagem_nao_e_prova_end_to_end(self):
        payload = {**EVIDENCIAS, "documents": 2000, "metrics_events": 100000}
        r = diagnostico_operacional_hf162(payload)
        self.assertFalse(r["teste_ponta_a_ponta"])


if __name__ == "__main__":
    unittest.main()
