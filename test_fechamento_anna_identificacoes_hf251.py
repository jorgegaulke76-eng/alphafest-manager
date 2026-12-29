"""HF251: regressão sintética de identificações no fechamento da Anna."""
import ast
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch

from operacao.anna_fechamento_service import comparar_fechamento


def linha(numero, status="Aprovado", **kwargs):
    return {"numero_proposta": numero, "status": status, **kwargs}


def fotografia(*linhas):
    return {"versao": 1, "registrado_em": "2026-12-04T08:00:00-03:00", "linhas": list(linhas)}


class TestesHF251(unittest.TestCase):
    def setUp(self):
        self.hoje = date(2026, 12, 4)

    def comparar(self, manha, historico, atual):
        return comparar_fechamento(fotografia(*manha), historico, self.hoje, agenda_atual=atual)

    def test_entrega_valida_exige_historico_unico(self):
        r = self.comparar(
            [linha("A"), linha("B")],
            [{"numero_proposta": "A", "aprovado": True, "entregue": True},
             {"numero_proposta": "B", "aprovado": True, "cancelado_cliente": True}],
            [],
        )
        self.assertEqual((r["resumo"]["entregues"], r["resumo"]["encerradas"]), (1, 1))
        self.assertEqual(r["resumo"]["identificacoes_a_conferir"], 0)

    def test_historico_duplicado_nao_prova_entrega(self):
        historico = [{"numero_proposta": "A", "aprovado": True, "entregue": True},
                     {"numero_proposta": "A", "aprovado": True}]
        original = deepcopy(historico)
        r = self.comparar([linha("A")], historico, [])
        self.assertEqual(r["resumo"]["entregues"], 0)
        self.assertEqual(r["resumo"]["encerradas"], 0)
        self.assertEqual(r["conferencia_identificacao"]["numeros_ambiguos"], 1)
        self.assertEqual(historico, original)

    def test_duplicado_na_manha_ou_agenda_atual(self):
        r = self.comparar([linha("A"), linha("A")],
                          [{"numero_proposta": "A", "aprovado": True, "entregue": True}],
                          [])
        self.assertEqual(r["resumo"]["entregues"], 0)
        self.assertEqual(r["conferencia_identificacao"]["numeros_ambiguos"], 1)
        r2 = self.comparar([linha("B")], [{"numero_proposta": "B"}],
                           [linha("B"), linha("B")])
        self.assertEqual(r2["resumo"]["avancaram"], 0)
        self.assertEqual(r2["conferencia_identificacao"]["numeros_ambiguos"], 1)

    def test_ausentes_e_placeholders_nao_viram_novos_ou_entregues(self):
        r = self.comparar(
            [linha("—"), linha("-"), linha(None), linha("A")],
            [{"numero_proposta": "A", "aprovado": True}, {"numero_proposta": "B"}],
            [linha("—"), linha(""), linha("B")],
        )
        self.assertEqual(r["resumo"]["entregues"], 0)
        self.assertEqual(r["conferencia_identificacao"]["linhas_sem_numero_manha"], 3)
        self.assertEqual(r["conferencia_identificacao"]["linhas_sem_numero_atual"], 2)
        self.assertEqual(r["resumo"]["novas"], 1)

    def test_saiu_da_agenda_sem_marco_nao_e_encerramento(self):
        r = self.comparar([linha("A")], [{"numero_proposta": "A", "aprovado": True}], [])
        self.assertEqual(r["resumo"]["encerradas"], 0)
        self.assertEqual(r["conferencia_identificacao"]["saidas_sem_marco_oficial"], 1)

    def test_saiu_da_agenda_sem_historico_nao_e_encerramento(self):
        r = self.comparar([linha("A")], [], [])
        self.assertEqual(r["resumo"]["entregues"], 0)
        self.assertEqual(r["conferencia_identificacao"]["numeros_unicos_sem_historico"], 1)

    def test_status_mudou_de_forma_confiavel(self):
        r = self.comparar(
            [linha("A", "Aguardando aprovação")],
            [{"numero_proposta": "A", "aprovado": True}],
            [linha("A", "Aprovado")],
        )
        self.assertEqual(r["resumo"]["avancaram"], 1)
        self.assertEqual(r["resumo"]["identificacoes_a_conferir"], 0)

    def test_pdf_e_interface_sinalizam_conferencia_sem_dados_pessoais(self):
        app = Path("app.py").read_text(encoding="utf-8")
        service = Path("operacao/anna_fechamento_service.py").read_text(encoding="utf-8")
        ast.parse(app)
        ast.parse(service)
        self.assertIn("Conferência manual das identificações — HF251", app)
        self.assertIn("Conferência de identificações:", service)
        self.assertNotIn("delete_document(", service)
        with patch("socket.create_connection", side_effect=AssertionError("rede")):
            self.comparar([linha("A")], [{"numero_proposta": "A"}], [])


if __name__ == "__main__":
    unittest.main()
