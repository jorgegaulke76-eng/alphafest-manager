"""HF73: consulta sem mutacao, dados reais ou conexao externa."""
import copy
import unittest
from consulta_roteiro_hf73 import consultar_categoria_hf73


class ConsultaRoteiroHF73(unittest.TestCase):
    def setUp(self):
        self.quadro = {
            "cadastro": [{"Proposta": "P1", "Situacao": "Sem atendimento vinculado",
                          "cliente": "Nome Secreto"}],
            "comercial": [
                {"Proposta": "P2", "Prioridade": "urgente", "whatsapp": "11999999999"},
                {"Proposta": "P3", "Prioridade": "alta"},
                {"Proposta": "P4", "Prioridade": "normal"},
            ],
        }
        self.sem_envio = [{"numero_proposta": "P5", "cliente_nome": "Nome Secreto"},
                          {"numero_proposta": "P5"}]

    def test_categorias_independentes(self):
        esperado = {"cadastro": "P1", "urgente": "P2", "alta": "P3",
                    "normal": "P4", "envio": "P5"}
        for categoria, numero in esperado.items():
            with self.subTest(categoria=categoria):
                r = consultar_categoria_hf73(categoria, self.quadro, self.sem_envio)
                self.assertEqual(r["total"], 1)
                self.assertEqual(r["registros"][0]["Proposta"], numero)

    def test_pesquisa_parcial_e_limitacao(self):
        q = {"comercial": [{"Proposta": f"ORC-{i:02}", "Prioridade": "alta"}
                           for i in range(12)]}
        r = consultar_categoria_hf73("alta", q, [], busca="ORC-0", limite=3)
        self.assertEqual(r["total"], 10)
        self.assertEqual(r["exibidos"], 3)
        self.assertEqual(len(r["registros"]), 3)

    def test_hf145_paginacao_sem_perder_registros(self):
        quadro = {"comercial": [
            {"Proposta": f"ORC-{i:03}", "Prioridade": "alta"}
            for i in range(71)
        ]}
        paginas = [
            consultar_categoria_hf73("alta", quadro, [], limite=30, pagina=n)
            for n in (1, 2, 3)
        ]
        self.assertEqual([p["exibidos"] for p in paginas], [30, 30, 11])
        self.assertEqual([p["pagina"] for p in paginas], [1, 2, 3])
        self.assertEqual([p["total_paginas"] for p in paginas], [3, 3, 3])
        numeros = [r["Proposta"] for p in paginas for r in p["registros"]]
        self.assertEqual(numeros, [f"ORC-{i:03}" for i in range(71)])

    def test_hf145_limites_de_pagina_e_pesquisa(self):
        quadro = {"comercial": [
            {"Proposta": f"ORC-{i:03}", "Prioridade": "urgente"}
            for i in range(35)
        ]}
        primeira = consultar_categoria_hf73("urgente", quadro, [], limite=10, pagina=-5)
        ultima = consultar_categoria_hf73("urgente", quadro, [], limite=10, pagina=999)
        filtrada = consultar_categoria_hf73("urgente", quadro, [], busca="ORC-034", pagina=9)
        self.assertEqual(primeira["pagina"], 1)
        self.assertEqual(ultima["pagina"], 4)
        self.assertEqual(ultima["exibidos"], 5)
        self.assertEqual(filtrada["pagina"], 1)
        self.assertEqual(filtrada["registros"][0]["Proposta"], "ORC-034")

    def test_sem_dados_pessoais_e_sem_mutacao(self):
        antes = copy.deepcopy((self.quadro, self.sem_envio))
        for categoria, _ in __import__("consulta_roteiro_hf73").CATEGORIAS:
            r = consultar_categoria_hf73(categoria, self.quadro, self.sem_envio)
            for registro in r["registros"]:
                self.assertNotIn("whatsapp", registro)
                self.assertNotIn("cliente", registro)
        self.assertEqual((self.quadro, self.sem_envio), antes)

    def test_vazio_e_invalido(self):
        self.assertEqual(consultar_categoria_hf73("x", None, None)["total"], 0)
        self.assertEqual(consultar_categoria_hf73("urgente", {}, [])["registros"], [])
        self.assertEqual(consultar_categoria_hf73("envio", {}, [None, {}])["total"], 0)


if __name__ == "__main__":
    unittest.main()
