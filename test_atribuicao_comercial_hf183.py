"""HF183: testes offline, sintéticos e sem efeitos colaterais."""
import ast
import copy
from pathlib import Path
import unittest
from atribuicao_comercial_hf183 import mapa_atribuicao_hf183


class AtribuicaoComercialHF183(unittest.TestCase):
    def test_ids_repetidos_entre_paginas_nao_geram_venda_duplicada(self):
        atendimentos = [{"id": " X "}, {"id": "X"}, {"id": "Y"}]
        propostas = [
            {"numero_proposta": "A", "atendimento_id": "X", "aprovado": True},
            {"numero_proposta": "B", "atendimento_id": "Y", "aprovado": True},
        ]
        antes = copy.deepcopy((atendimentos, propostas))
        r = mapa_atribuicao_hf183(atendimentos, propostas)
        self.assertNotIn("X", r["mapa"])
        self.assertEqual(len(r["mapa"]["Y"]), 1)
        self.assertEqual(r["pendentes"]["atendimento_repetido"], 1)
        self.assertEqual((atendimentos, propostas), antes)

    def test_propostas_repetidas_ou_sem_numero_nao_inflam_resultados(self):
        a = [{"id": "A"}]
        p = [
            {"numero_proposta": "D", "atendimento_id": "A"},
            {"numero_proposta": " D ", "atendimento_id": "A"},
            {"atendimento_id": "A"},
            {"numero_proposta": "OK", "atendimento_id": "A"},
        ]
        r = mapa_atribuicao_hf183(a, p)
        self.assertEqual(len(r["mapa"]["A"]), 1)
        self.assertEqual(r["pendentes"]["numero_repetido"], 2)
        self.assertEqual(r["pendentes"]["proposta_sem_numero"], 1)

    def test_incompletos_e_invalidos(self):
        r = mapa_atribuicao_hf183([{"id": "A"}], [
            {"numero_proposta": "1"},
            {"numero_proposta": "2", "atendimento_id": "INEXISTENTE"},
            None, {"numero_proposta": "3", "atendimento_id": "A"},
        ])
        self.assertEqual(r["total_pendentes"], 3)
        self.assertEqual(len(r["mapa"]["A"]), 1)
        self.assertEqual(mapa_atribuicao_hf183([], [])["total_pendentes"], 0)

    def test_integra_fila_e_funil_sem_escrita(self):
        src = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(src)
        self.assertIn("mapa_atribuicao_hf183(itens, historico)", src)
        self.assertIn('propostas_map = atribuicao_hf183["mapa"]', src)
        self.assertIn('atribuicao_hf183["total_pendentes"]', src)


if __name__ == "__main__":
    unittest.main()
