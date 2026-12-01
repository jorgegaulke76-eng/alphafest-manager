"""HF163: exportacao de numeros ficticios, sem PII e sem escrita."""
import copy
import unittest
from exportacao_consulta_hf163 import exportar_pagina_hf163
from consulta_roteiro_hf73 import consultar_categoria_hf73


class ExportacaoHF163(unittest.TestCase):
    def test_exporta_somente_pagina_atual(self):
        quadro = {"comercial": [
            {"Proposta": f"ORC-{i:03}", "Prioridade": "alta"} for i in range(45)
        ]}
        consulta = consultar_categoria_hf73("alta", quadro, [], limite=30, pagina=2)
        antes = copy.deepcopy(consulta)
        r = exportar_pagina_hf163("alta", consulta)
        self.assertTrue(r["valido"])
        self.assertEqual(r["quantidade"], 15)
        self.assertIn("ORC-030", r["texto"])
        self.assertIn("ORC-044", r["texto"])
        self.assertNotIn("ORC-029", r["texto"])
        self.assertEqual(consulta, antes)

    def test_nao_exporta_dados_pessoais(self):
        consulta = {"pagina": 1, "total_paginas": 1, "registros": [
            {"Proposta": "A-123", "Nome": "Cliente Secreto",
             "Telefone": "11999999999", "Valor": 2000}
        ]}
        r = exportar_pagina_hf163("normal", consulta)
        self.assertTrue(r["valido"])
        self.assertIn("A-123", r["texto"])
        for segredo in ("Cliente Secreto", "11999999999", "2000"):
            self.assertNotIn(segredo, r["texto"])

    def test_rejeita_injecao_formula_e_quebra_linha(self):
        for numero in ("=1+2", "+SOMA(A1:A2)", "-100", "@CMD", "A\nTelefone: 123", "../token", "", "á"):
            consulta = {"pagina": 1, "total_paginas": 1, "registros": [{"Proposta": numero}]}
            self.assertFalse(exportar_pagina_hf163("alta", consulta)["valido"], numero)

    def test_rejeita_categoria_ou_registro_invalidos(self):
        base = {"pagina": 1, "total_paginas": 1, "registros": [{"Proposta": "P9"}]}
        self.assertFalse(exportar_pagina_hf163("desconhecida", base)["valido"])
        self.assertFalse(exportar_pagina_hf163("normal", None)["valido"])
        self.assertFalse(exportar_pagina_hf163("normal", {"pagina": 0, **{k:v for k,v in base.items() if k != "pagina"}})["valido"])
        self.assertFalse(exportar_pagina_hf163("normal", {"pagina": 1, "total_paginas": 1, "registros": [None]})["valido"])

    def test_deduplica_sem_criar_oportunidades(self):
        consulta = {"pagina": 1, "total_paginas": 1,
                    "registros": [{"Proposta": "P1"}, {"Proposta": "P1"}]}
        r = exportar_pagina_hf163("urgente", consulta)
        self.assertEqual(r["quantidade"], 1)
        self.assertEqual(r["texto"].count("\nP1\n"), 1)


if __name__ == "__main__":
    unittest.main()
