"""HF226-HF230 — regressões de leitura, segurança e tela com fixtures fictícias."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import unittest
from unittest.mock import patch
from operacao.operacao_avancada_hf226_230 import (
    desempenho_hf226, layout_executivo_hf227, qualidade_comercial_hf228,
    resumo_producao_hf229, confiabilidade_hf230,
)


class OperacaoAvancadaHF226HF230(unittest.TestCase):
    def test_hf226_medicao_sem_rotulo_de_benchmark(self):
        for v in (None, "0.5", True, -1, float("inf"), float("nan")):
            self.assertIsNone(desempenho_hf226(v)["tempo_ms"])
        r = desempenho_hf226(0.125)
        self.assertEqual(r["tempo_ms"], 125.0)
        self.assertFalse(r["comparacao_historica"])

    def test_hf227_distribuicao_de_cartoes(self):
        self.assertEqual(layout_executivo_hf227(), ((3, 2), (3, 2)))

    def test_hf228_duplicidade_e_privacidade(self):
        entrada = [
            {"numero_proposta": "P-01", "aprovado": True,
             "cliente_nome": "CLIENTE-FICTICIO", "telefone": "11988887777"},
            {"numero_proposta": " P-01 ", "aprovado": False},
            {"numero_proposta": "", "aprovado": "talvez"},
            None,
        ]
        antes = deepcopy(entrada)
        r = qualidade_comercial_hf228(entrada)
        self.assertEqual(r["registros_avaliados"], 3)
        self.assertEqual(r["sinais"][0]["Ocorrências"], 1)
        self.assertEqual(r["sinais"][1]["Ocorrências"], 1)
        self.assertTrue(r["sinais_sobrepostos"])
        self.assertNotIn("CLIENTE-FICTICIO", str(r))
        self.assertNotIn("11988887777", str(r))
        self.assertNotIn("P-01", str(r))
        self.assertEqual(entrada, antes)

    def test_hf228_vazio_e_legado(self):
        self.assertEqual(qualidade_comercial_hf228(None)["registros_avaliados"], 0)
        self.assertEqual(qualidade_comercial_hf228([{"numero_proposta": "N/A"}])["sinais"][0]["Ocorrências"], 1)

    def test_hf229_contagem_por_tarefa_nao_por_pedido(self):
        tarefas = [
            {"numero_proposta": "1", "status": "Em produção", "data_entrega": "2026-12-02"},
            {"numero_proposta": "1", "status": "Pronto", "data_entrega": "2026-12-03"},
            {"numero_proposta": "2", "status": "Pedido recebido", "data_entrega": None},
            {"numero_proposta": "3", "status": "Entregue", "data_entrega": "2026-12-01"},
            {"numero_proposta": "4", "status": "Em produção", "ativa": False},
            {"numero_proposta": "5", "status": None, "data_entrega": "2026-12-04"},
        ]
        antes = deepcopy(tarefas)
        r = resumo_producao_hf229(tarefas, date(2026, 12, 3))
        self.assertEqual(r["totais"]["Tarefas ativas"], 4)
        self.assertEqual(r["totais"]["Tarefas em atraso"], 1)
        self.assertEqual(r["totais"]["Tarefas com entrega hoje"], 1)
        self.assertEqual(r["totais"]["Tarefas sem data válida"], 1)
        self.assertEqual(r["totais"]["Tarefas sem etapa explícita"], 1)
        self.assertEqual(tarefas, antes)

    def test_hf230_sem_alertas_nao_significa_backup_seguro(self):
        q = qualidade_comercial_hf228([])
        p = resumo_producao_hf229([], date(2026, 12, 3))
        r = confiabilidade_hf230(q, p)
        self.assertFalse(r["backup_real_comprovado"])
        self.assertIn("Sem alertas nesses indicadores", r["estado"])
        with_alerta = confiabilidade_hf230({"sinais_somados": 1}, p)
        self.assertEqual(with_alerta["estado"], "Conferência recomendada")
        self.assertFalse(confiabilidade_hf230(None, None)["backup_real_comprovado"])

    def test_nenhum_efeito_de_rede(self):
        with patch("socket.create_connection", side_effect=AssertionError("rede")):
            desempenho_hf226(1)
            qualidade_comercial_hf228([])
            resumo_producao_hf229([], date(2026, 12, 3))

    def test_painel_integrado_sob_demanda(self):
        texto = Path("app.py").read_text(encoding="utf-8")
        self.assertIn("qualidade_comercial_hf228(historico_exec)", texto)
        self.assertIn("resumo_producao_hf229(tarefas_exec, hoje_exec)", texto)
        self.assertIn("confiabilidade_hf230(qualidade_hf228, producao_hf229)", texto)
        self.assertIn('key="hf226_hf230_executar"', texto)
        self.assertIn('eo1, eo2, eo3 = st.columns(3)', texto)
        self.assertIn('eo4, eo5 = st.columns(2)', texto)


if __name__ == "__main__":
    unittest.main()
