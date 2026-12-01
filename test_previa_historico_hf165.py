"""HF165: prévia de status com registros sintéticos e sem dados pessoais."""
import copy
import unittest
from previa_historico_hf165 import previa_proposta_hf165


class PreviaHF165(unittest.TestCase):
    def test_proposta_encontrada_so_retorna_status_oficiais(self):
        historico = [{"numero_proposta": "P-1", "aprovado": True, "pago": False,
                      "cliente_nome": "Pessoa Ficticia", "whatsapp": "11999999999",
                      "valor_total": 1500}]
        original = copy.deepcopy(historico)
        result = previa_proposta_hf165("P-1", historico)
        self.assertEqual(result["estado"], "encontrada")
        self.assertTrue(result["indicadores"]["aprovado"])
        self.assertFalse(result["indicadores"]["pago"])
        self.assertEqual(historico, original)
        for sigilo in ("Pessoa Ficticia", "11999999999", "1500"):
            self.assertNotIn(sigilo, str(result))

    def test_duplicata_nao_escolhe_primeiro_status(self):
        historico = [
            {"numero_proposta": "P2", "aprovado": True},
            {"numero_proposta": "P2", "status_comercial": "recusado"},
        ]
        for registros in (historico, list(reversed(historico))):
            result = previa_proposta_hf165("P2", registros)
            self.assertEqual(result, {"estado": "numero_duplicado", "indicadores": {}})

    def test_nao_encontrado_ou_invalido(self):
        self.assertEqual(previa_proposta_hf165("P9", [])["estado"], "nao_encontrada")
        self.assertEqual(previa_proposta_hf165("P9", None)["estado"], "historico_indisponivel")
        for numero in ("../file", "=1+2", "P\n2", "", "á"):
            self.assertEqual(previa_proposta_hf165(numero, [])["estado"], "numero_invalido")

    def test_conclusao_nao_confunde_pago_com_entregue(self):
        r = previa_proposta_hf165("P3", [
            {"numero_proposta": "P3", "aprovado": True, "pago": True, "entregue": False},
        ])
        self.assertFalse(r["indicadores"]["concluida"])
        self.assertTrue(r["indicadores"]["pago"])

    def test_encerramento_oficial(self):
        r = previa_proposta_hf165("P4", [
            {"numero_proposta": "P4", "status_comercial": "recusado"},
        ])
        self.assertTrue(r["indicadores"]["encerrada"])
        self.assertFalse(r["indicadores"]["aprovado"])


if __name__ == "__main__":
    unittest.main()
