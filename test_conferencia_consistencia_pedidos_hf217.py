"""HF217 — fixtures sem clientes e testes sem modificacoes de dados."""
import ast
import copy
from pathlib import Path
import unittest

from conferencia_consistencia_pedidos_hf217 import conferencia_consistencia_hf217


class ConsistenciaPedidosHF217(unittest.TestCase):
    def test_sem_alertas_em_pedidos_coerentes(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "P1", "aprovado": True, "pronto": True},
            {"numero_proposta": "P2", "aprovado": True, "pago": True},
        ])
        self.assertEqual(r["alertas_para_conferencia"], 0)
        self.assertFalse(r["dados_alterados"])
        self.assertFalse(r["reconciliacao_automatica"])

    def test_duplicados_mesmo_status_nao_contam_como_conflito(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": " X ", "aprovado": True},
            {"numero_proposta": "X", "Aprovado": True},
        ])
        self.assertEqual(r["numeros_duplicados_com_status_divergentes"], 0)

    def test_duplicados_com_status_divergentes(self):
        dados = [
            {"numero_proposta": " X ", "aprovado": True, "pronto": False},
            {"numero_proposta": "X", "aprovado": True, "pronto": True},
        ]
        for registros in (dados, list(reversed(dados))):
            r = conferencia_consistencia_hf217(registros)
            self.assertEqual(r["numeros_duplicados_com_status_divergentes"], 1)

    def test_varios_registros_mesmo_numero_contam_uma_vez(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "X", "pago": False},
            {"numero_proposta": "X", "pago": True},
            {"numero_proposta": "X", "pago": False},
        ])
        self.assertEqual(r["numeros_duplicados_com_status_divergentes"], 1)

    def test_alias_conflitante_sem_mudar_fonte_unica(self):
        dados = [{"numero_proposta": "A", "aprovado": False,
                  "Aprovado": True, "pago": False, "Pago": True}]
        before = copy.deepcopy(dados)
        r = conferencia_consistencia_hf217(dados)
        self.assertEqual(r["registros_com_alias_status_conflitante"], 1)
        self.assertEqual(dados, before)

    def test_alias_equivalente_nao_gera_alerta(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "A", "aprovado": "Sim", "Aprovado": True}])
        self.assertEqual(r["registros_com_alias_status_conflitante"], 0)

    def test_marcador_ambiguo_e_sinal_para_conferencia(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "A", "aprovado": "talvez"}])
        self.assertEqual(r["registros_com_marcador_status_ambiguo"], 1)
        self.assertTrue(r["alertas_sobrepostos"])

    def test_marcadores_legados_conhecidos_nao_sao_ambiguos(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "A", "aprovado": "Sim", "Pago": "Não",
             "Pronto": "pendente"}])
        self.assertEqual(r["registros_com_marcador_status_ambiguo"], 0)

    def test_entregue_sem_pronto_explicito_e_apenas_sinal(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "A", "aprovado": True, "entregue": True}])
        self.assertEqual(r["entregues_sem_pronto_explicito"], 1)
        self.assertFalse(r["reconciliacao_automatica"])

    def test_entregue_com_pronto_explicito_nao_e_sinal(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "A", "entregue": True, "Pronto": True}])
        self.assertEqual(r["entregues_sem_pronto_explicito"], 0)

    def test_cancelado_com_progresso_nao_gera_correcao(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "A", "cancelado_cliente": True,
             "aprovado": True, "pago": True}])
        self.assertEqual(r["cancelados_com_progresso_operacional"], 1)
        self.assertFalse(r["dados_alterados"])

    def test_cancelado_sem_progresso_nao_e_inconsistencia(self):
        r = conferencia_consistencia_hf217([
            {"numero_proposta": "A", "cancelado_cliente": True}])
        self.assertEqual(r["cancelados_com_progresso_operacional"], 0)

    def test_invalidos_e_sem_id_nao_sao_inventados_como_duplicados(self):
        r = conferencia_consistencia_hf217([
            None, "invalido", {"numero_proposta": None},
            {"numero_proposta": "", "aprovado": True}])
        self.assertEqual(r["registros_avaliados"], 2)
        self.assertEqual(r["numeros_duplicados_com_status_divergentes"], 0)

    def test_nao_exibe_id_nome_telefone_ou_dados(self):
        dados = [{"numero_proposta": "PEDIDO-CLIENTE-123",
                  "cliente_nome": "PESSOA TESTE",
                  "telefone": "11999999999",
                  "aprovado": "talvez"}]
        r = conferencia_consistencia_hf217(dados)
        self.assertNotIn("PEDIDO-CLIENTE-123", str(r))
        self.assertNotIn("PESSOA TESTE", str(r))
        self.assertNotIn("11999999999", str(r))

    def test_vazio(self):
        self.assertEqual(conferencia_consistencia_hf217(None)["registros_avaliados"], 0)

    def test_integracao_no_expander_ja_existente(self):
        texto = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(texto)
        self.assertIn("conferencia_consistencia_hf217(historico)", texto)
        self.assertIn("Conferência de pedidos, pagamentos e entregas", texto)
        self.assertIn('hf217_resumo["numeros_duplicados_com_status_divergentes"]', texto)
        self.assertIn("Nenhum pedido foi alterado.", texto)


if __name__ == "__main__":
    unittest.main()
