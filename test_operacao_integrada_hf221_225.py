"""Regressoes isoladas das cinco melhorias, com dados sinteticos."""
import copy
from datetime import datetime, timezone
from pathlib import Path
import unittest
from unittest.mock import patch
from operacao.operacao_integrada_hf221_225 import (
    alertas_hf221, registrar_amostra_hf221, desempenho_hf222,
    visualizacao_mobile_hf223, integracoes_hf224, resumo_executivo_hf225,
)


class OperacaoIntegrada(unittest.TestCase):
    def test_hf221_alerta_sem_vazamento(self):
        segredo = "bearer-token-ficticio"
        entrada = {"integridade_ok": False, "backup_ok": False, "error": segredo}
        original = copy.deepcopy(entrada)
        eventos = alertas_hf221(entrada)
        self.assertGreater(len(eventos), 0)
        self.assertNotIn(segredo, str(eventos))
        self.assertEqual(entrada, original)

    def test_hf221_historico_limitado_somente_memoria(self):
        instante = datetime(2026, 12, 3, tzinfo=timezone.utc)
        historico = []
        for _ in range(25):
            historico = registrar_amostra_hf221(historico, {}, instante)
        self.assertEqual(len(historico), 20)
        self.assertEqual(historico[-1]["instante"], instante.isoformat(timespec="seconds"))

    def test_hf222_tempo_invalido(self):
        for t in (-1, True, None, float("nan"), float("inf")):
            self.assertIsNone(desempenho_hf222(t)["duracao_ms"])
        self.assertEqual(desempenho_hf222(0.125)["duracao_ms"], 125)

    def test_hf223_mobile(self):
        self.assertEqual(visualizacao_mobile_hf223(390)["colunas_recomendadas"], 1)
        self.assertEqual(visualizacao_mobile_hf223(850)["colunas_recomendadas"], 2)
        self.assertEqual(visualizacao_mobile_hf223(1440)["colunas_recomendadas"], 4)

    def test_hf224_nao_afirma_integracoes_nao_testadas(self):
        status = integracoes_hf224({"supabase_ok": True}, {"estado": "respondeu"})
        self.assertIn("somente alcance", status[1]["Situacao"])
        self.assertTrue(all(x["Situacao"] == "Nao verificado" for x in status[2:]))

    def test_hf225_respeita_contadores_oficiais(self):
        data = {"atendimentos_abertos": 12, "atrasados_operacionais": 3,
                "pagamentos_pendentes": "nao informado", "cliente": "Nome ficticio"}
        before = copy.deepcopy(data)
        resumo = resumo_executivo_hf225(data)
        self.assertEqual(resumo["linhas"][0]["Total"], 12)
        self.assertEqual(resumo["linhas"][5]["Total"], 3)
        self.assertIsNone(resumo["linhas"][6]["Total"])
        self.assertNotIn("Nome ficticio", str(resumo))
        self.assertEqual(data, before)

    def test_nenhuma_rotina_faz_rede(self):
        with patch("socket.create_connection", side_effect=AssertionError("rede")):
            alertas_hf221({})
            desempenho_hf222(1)
            integracoes_hf224({})
            resumo_executivo_hf225({})

    def test_integracao_em_telas_reais(self):
        health = Path("system_health_ui.py").read_text(encoding="utf-8")
        self.assertIn("alertas_hf221(diag)", health)
        self.assertIn("integracoes_hf224(diag, resultado_site)", health)
        self.assertIn("desempenho_hf222(", health)
        app = Path("app.py").read_text(encoding="utf-8")
        self.assertIn("resumo_executivo_hf225(indicadores_exec)", app)


if __name__ == "__main__":
    unittest.main()
