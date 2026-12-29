"""HF181: impedir ações em registros ambíguos sem alterar a base."""
import ast
import copy
import unittest
from pathlib import Path
from ids_captacao_hf181 import validar_ids_captacao_hf181, estado_id_captacao_hf181


class IDsCaptacaoHF181(unittest.TestCase):
    def test_ids_repetidos_em_paginas_ou_filtros_distintos(self):
        itens = [
            {"id": "ABC", "cliente": "Pessoa fictícia A"},
            {"id": "UNICO", "cliente": "Pessoa fictícia B"},
            {"id": " ABC ", "cliente": "Pessoa fictícia C"},
        ]
        original = copy.deepcopy(itens)
        d = validar_ids_captacao_hf181(itens)
        self.assertEqual(estado_id_captacao_hf181(itens[0], d), "repetido")
        self.assertEqual(estado_id_captacao_hf181(itens[2], d), "repetido")
        self.assertEqual(estado_id_captacao_hf181(itens[1], d), "seguro")
        self.assertEqual(itens, original)

    def test_ids_ausentes_nao_sao_seguros(self):
        itens = [{"id": ""}, {"id": "  "}, {}, {"id": None}, {"id": "OK"}]
        d = validar_ids_captacao_hf181(itens)
        for item in itens[:4]:
            self.assertEqual(estado_id_captacao_hf181(item, d), "ausente")
        self.assertEqual(estado_id_captacao_hf181(itens[-1], d), "seguro")

    def test_nao_confiar_em_diagnostico_ausente(self):
        self.assertEqual(estado_id_captacao_hf181({"id": "P"}, None), "invalido")
        self.assertEqual(estado_id_captacao_hf181({"id": "P"}, {}), "invalido")

    def test_interface_bloqueia_antes_das_acoes(self):
        source = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn("validar_ids_captacao_hf181(itens)", source)
        start = source.index('for item in paginacao_hf177["registros"]:')
        block = source[start:source.index("with tab_funil:", start)]
        # O bloqueio deve ocorrer antes de qualquer formulário, seja em
        # colunas ou containers; layout não altera a proteção HF181.
        marco_formulario = block.index('esq, dir_ = ')
        self.assertLess(block.index('if situacao_id_hf181 != "seguro":'), marco_formulario)
        self.assertIn("continue", block[:marco_formulario])
        self.assertIn('key=f"opp_salvar_', block)

if __name__ == "__main__":
    unittest.main()
