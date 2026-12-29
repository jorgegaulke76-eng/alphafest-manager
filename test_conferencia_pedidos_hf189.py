"""Testes sinteticos HF189: estados oficiais e ausencia de efeitos colaterais."""
import ast
import copy
from pathlib import Path
import unittest

from conferencia_pedidos_hf189 import conferencia_pedidos_hf189


class ConferenciaPedidosHF189(unittest.TestCase):
    def test_conferencia_respeita_fonte_unica_e_sem_mutacoes(self):
        dados = [
            {"numero_proposta": "A", "Aprovado": True, "Pronto": True, "Pago": False},
            {"numero_proposta": "B", "aprovado": True, "entregue": True, "pago": False},
            {"numero_proposta": "C", "aprovado": True, "Entregue": True,
             "modalidade_cobranca": "mensalista"},
            {"numero_proposta": "D", "aprovado": False, "entregue": True},
            {"numero_proposta": "E", "pago": True, "aprovado": False},
            {"numero_proposta": "F", "aprovado": True, "pago": True, "entregue": True},
        ]
        antes = copy.deepcopy(dados)
        r = conferencia_pedidos_hf189(dados)
        self.assertEqual(dados, antes)
        self.assertEqual(r["aprovados_aguardando_entrega"], 1)
        self.assertEqual(r["prontos_aguardando_entrega"], 1)
        self.assertEqual(r["entregues_pagamento_nao_registrado"], 1)
        self.assertEqual(r["entregues_sem_aprovacao"], 1)
        self.assertEqual(r["prontos_sem_aprovacao"], 1)
        self.assertEqual(r["pagos_sem_aprovacao"], 1)

    def test_duplicatas_nao_viram_dois_pedidos(self):
        dados = [
            {"numero_proposta": " X ", "aprovado": True, "entregue": False},
            {"numero_proposta": "X", "aprovado": True, "entregue": True},
            {"numero_proposta": "OK", "aprovado": True, "pronto": True},
            {"numero_proposta": ""},
            None,
        ]
        for registros in (dados, list(reversed(dados))):
            r = conferencia_pedidos_hf189(registros)
            self.assertEqual(r["numeros_duplicados"], 1)
            self.assertEqual(r["registros_duplicados"], 2)
            self.assertEqual(r["propostas_confiaveis"], 1)
            self.assertEqual(r["aprovados_aguardando_entrega"], 1)
            self.assertEqual(r["sem_numero"], 1)
            self.assertEqual(r["invalidos"], 1)

    def test_cancelamento_nao_aparece_como_pedido_ativo(self):
        r = conferencia_pedidos_hf189([
            {"numero_proposta": "Y", "aprovado": True, "Pronto": True,
             "cancelado_cliente": True},
        ])
        self.assertEqual(r["aprovados_aguardando_entrega"], 0)
        self.assertEqual(r["prontos_aguardando_entrega"], 0)

    def test_integracao_apenas_leitura_na_aba_resultados(self):
        src = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(src)
        self.assertIn("conferencia_pedidos_hf189(historico)", src)
        self.assertIn("Conferência de pedidos, pagamentos e entregas", src)
        self.assertIn('hf189_resumo["entregues_pagamento_nao_registrado"]', src)

    def test_vazio(self):
        r = conferencia_pedidos_hf189(None)
        self.assertEqual(r["propostas_confiaveis"], 0)
        self.assertEqual(r["pendencias_estruturais"], 0)


if __name__ == "__main__":
    unittest.main()
