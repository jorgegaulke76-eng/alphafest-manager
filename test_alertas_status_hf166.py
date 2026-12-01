"""HF166: avisos sintéticos, usando prévia oficial e sem alterar clientes."""
import copy
import unittest
from alertas_status_hf166 import alertas_status_hf166
from previa_historico_hf165 import previa_proposta_hf165


class AlertasStatusHF166(unittest.TestCase):
    def test_normal_nao_gera_alarme(self):
        previa = previa_proposta_hf165("P1", [{"numero_proposta": "P1", "aprovado": True, "pago": True}])
        self.assertEqual(alertas_status_hf166(previa)["motivos"], [])

    def test_produto_pronto_sem_aprovacao_precisa_conferencia(self):
        dados = [{"numero_proposta": "P2", "pronto": True}]
        original = copy.deepcopy(dados)
        alerta = alertas_status_hf166(previa_proposta_hf165("P2", dados))
        self.assertTrue(alerta["conferir"])
        self.assertTrue(any("sem aprovação" in x for x in alerta["motivos"]))
        self.assertEqual(dados, original)

    def test_entregue_sem_aprovacao_precisa_conferencia(self):
        alerta = alertas_status_hf166(previa_proposta_hf165("P3", [
            {"numero_proposta": "P3", "entregue": True}
        ]))
        self.assertTrue(alerta["conferir"])

    def test_encerramento_e_conclusao_simultaneos(self):
        alerta = alertas_status_hf166(previa_proposta_hf165("P4", [
            {"numero_proposta": "P4", "status_comercial": "recusado",
             "aprovado": True, "entregue": True}
        ]))
        self.assertTrue(alerta["conferir"])
        self.assertTrue(any("juntos" in x for x in alerta["motivos"]))

    def test_numeros_duplicados_nao_fazem_classificacao(self):
        previa = previa_proposta_hf165("P5", [
            {"numero_proposta": "P5", "aprovado": True},
            {"numero_proposta": "P5", "pronto": True}
        ])
        r = alertas_status_hf166(previa)
        self.assertFalse(r["status_confiavel"])
        self.assertFalse(r["conferir"])

    def test_previas_invalidas_falham_fechado(self):
        for valor in (None, [], {}, {"estado": "encontrada"},
                      {"estado": "encontrada", "indicadores": {"aprovado": 1}}):
            r = alertas_status_hf166(valor)
            self.assertFalse(r["status_confiavel"])

    def test_nao_expõe_pii_em_alertas(self):
        previa = previa_proposta_hf165("P6", [
            {"numero_proposta": "P6", "pronto": True, "cliente_nome": "Cliente Ficticio",
             "telefone": "11999999999", "valor_total": 9999}
        ])
        r = alertas_status_hf166(previa)
        for dado in ("Cliente Ficticio", "11999999999", "9999"):
            self.assertNotIn(dado, str(r))


if __name__ == "__main__":
    unittest.main()
