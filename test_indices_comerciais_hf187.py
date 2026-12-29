"""HF187: equivalencia funcional e nao mutacao de resumos em memoria."""
import ast
import copy
from pathlib import Path
import unittest
from indices_comerciais_hf187 import agrupar_por_origem_hf187, resumir_aprovacoes_hf187


class IndicesComerciaisHF187(unittest.TestCase):
    def test_agrupa_todos_os_canais_uma_vez_sem_mutacao(self):
        itens = [{"canal": "Google", "id": "1"}, {"canal": "Instagram", "id": "2"},
                 {"canal": "Google", "id": "3"}]
        antes = copy.deepcopy(itens)
        grupos = agrupar_por_origem_hf187(itens, lambda p: p["canal"])
        self.assertEqual([x["id"] for x in grupos["Google"]], ["1", "3"])
        self.assertEqual([x["id"] for x in grupos["Instagram"]], ["2"])
        self.assertEqual(itens, antes)

    def test_aprovados_e_valores_identicos_a_calculo_sob_demanda(self):
        mapa = {
            "A": [{"numero_proposta": "P1", "aprovado": True, "valor_total": 10.5},
                  {"numero_proposta": "P2", "aprovado": False, "valor_total": 70}],
            "B": [{"numero_proposta": "P3", "aprovado": True, "valor_total": 25}],
            "C": [],
        }
        antes = copy.deepcopy(mapa)
        def aprovadas(item, por_id):
            return [p for p in por_id.get(item["id"], ()) if p.get("aprovado")]
        def valor(p):
            return p["valor_total"]
        r = resumir_aprovacoes_hf187(mapa, aprovadas, valor)
        self.assertEqual(r["venda_por_id"], {"A": True, "B": True, "C": False})
        self.assertEqual(r["valor_por_id"], {"A": 10.5, "B": 25, "C": 0})
        self.assertEqual(mapa, antes)
        self.assertEqual(resumir_aprovacoes_hf187({}, aprovadas, valor),
                         {"venda_por_id": {}, "valor_por_id": {}})

    def test_integracao_faz_agregacao_antes_das_abas(self):
        source = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn("agrupar_por_origem_hf187(captacoes, _origem)", source)
        self.assertIn("resumir_aprovacoes_hf187(", source)
        self.assertIn('grupos_origem_hf187[canal_nome]', source)
        self.assertIn('valor_por_id_hf187.get(str(i.get("id") or ""), 0.0)', source)


if __name__ == "__main__":
    unittest.main()
