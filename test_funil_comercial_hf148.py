"""HF148: testes com propostas sinteticas sem banco."""
import copy
import unittest
from funil_comercial_hf148 import diagnostico_funil_hf148


class FunilHF148(unittest.TestCase):
    def test_separa_aprovadas_encerradas_e_abertas(self):
        dados = [
            {"numero_proposta": "A", "aprovado": True, "pago": False},
            {"numero_proposta": "B", "enviado": True},
            {"numero_proposta": "C", "enviado": False},
            {"numero_proposta": "D", "status_comercial": "recusado", "enviado": True},
            {"numero_proposta": "E", "aprovado": True, "entregue": True},
        ]
        original = copy.deepcopy(dados)
        resumo = diagnostico_funil_hf148(dados)
        self.assertEqual(resumo["total_identificadas"], 5)
        self.assertEqual(resumo["aprovadas_nao_encerradas"], 2)
        self.assertEqual(resumo["encerradas"], 1)
        self.assertEqual(resumo["abertas_nao_aprovadas"], 2)
        self.assertEqual(resumo["abertas_com_registro_envio"], 1)
        self.assertEqual(resumo["abertas_sem_registro_envio"], 1)
        self.assertEqual(dados, original)

    def test_duplicatas_e_invalidos_nao_criam_leads(self):
        resumo = diagnostico_funil_hf148([
            {"numero_proposta": "P1", "enviado": True},
            {"numero_proposta": "P1", "enviado": True},
            {"numero_proposta": "", "enviado": True},
            None, "ruim",
        ])
        self.assertEqual(resumo["total_identificadas"], 1)
        self.assertEqual(resumo["numeros_duplicados"], 1)
        self.assertEqual(resumo["registros_sem_numero"], 1)
        self.assertEqual(resumo["registros_invalidos"], 2)

    def test_encerramento_antigo_nao_oculta_pedido_pago(self):
        r = diagnostico_funil_hf148([
            {"numero_proposta": "P2", "nao_fechado_sem_retorno": True,
             "pago": True, "aprovado": True},
            {"numero_proposta": "P3", "cancelado_cliente": True,
             "aprovado": True},
        ])
        self.assertEqual(r["aprovadas_nao_encerradas"], 1)
        self.assertEqual(r["encerradas"], 1)

    def test_resultado_sem_dados_pessoais(self):
        result = diagnostico_funil_hf148([
            {"numero_proposta": "P1", "cliente_nome": "Cliente Confidencial",
             "whatsapp": "11999999999"}
        ])
        self.assertNotIn("Cliente Confidencial", str(result))
        self.assertNotIn("11999999999", str(result))

    def test_vazio(self):
        self.assertEqual(diagnostico_funil_hf148(None)["total_identificadas"], 0)


if __name__ == "__main__":
    unittest.main()
