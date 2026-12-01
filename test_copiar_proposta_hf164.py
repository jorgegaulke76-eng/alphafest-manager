"""HF164: seleção de números da página sem PII, mensagens ou escrita."""
import copy
import unittest
from copiar_proposta_hf164 import numeros_copiaveis_hf164
from consulta_roteiro_hf73 import consultar_categoria_hf73


class CopiaHF164(unittest.TestCase):
    def test_apenas_pagina_atual(self):
        quadro = {"comercial": [{"Proposta": f"P-{n:03}", "Prioridade": "urgente"}
                                for n in range(65)]}
        consulta = consultar_categoria_hf73("urgente", quadro, [], limite=30, pagina=3)
        original = copy.deepcopy(consulta)
        self.assertEqual(numeros_copiaveis_hf164(consulta),
                         [f"P-{n:03}" for n in range(60, 65)])
        self.assertEqual(consulta, original)

    def test_nao_expoe_dados_pessoais(self):
        consulta = {"registros": [
            {"Proposta": "P-11", "Cliente": "Nome Ficticio", "Telefone": "11999999999"}
        ]}
        self.assertEqual(numeros_copiaveis_hf164(consulta), ["P-11"])

    def test_duplicatas_sao_unicas(self):
        self.assertEqual(numeros_copiaveis_hf164({
            "registros": [{"Proposta": "P1"}, {"Proposta": "P1"}, {"Proposta": "P2"}]
        }), ["P1", "P2"])

    def test_numero_inseguro_bloqueia_toda_a_lista(self):
        for item in ("=1+1", "../segredo", "@CMD", "abc\ntelefone", ""):
            self.assertEqual(numeros_copiaveis_hf164({
                "registros": [{"Proposta": "P1"}, {"Proposta": item}]
            }), [], item)

    def test_entrada_invalida(self):
        for value in (None, [], {}, {"registros": [None]},
                      {"registros": [{}]}, {"registros": [1]}):
            self.assertEqual(numeros_copiaveis_hf164(value), [])


if __name__ == "__main__":
    unittest.main()
