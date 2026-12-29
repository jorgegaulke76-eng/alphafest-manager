"""HF182: testes sintéticos sem escrita em dados operacionais."""
import ast
import copy
from pathlib import Path
import unittest

from conferencia_ids_captacao_hf182 import resumo_ids_captacao_hf182


class ConferenciaIDsHF182(unittest.TestCase):
    def test_contagem_abrange_toda_a_base(self):
        itens = [{"id": "a"}, {"id": " a "}, {"id": "b"},
                 {"id": None}, {}, {"id": " "}, "invalido"]
        antes = copy.deepcopy(itens)
        resumo = resumo_ids_captacao_hf182(itens)
        self.assertEqual(resumo, {"repetidos": 2, "ausentes": 3,
                                 "invalidos": 1, "seguros": 1,
                                 "pendentes": 6, "total": 7})
        self.assertEqual(itens, antes)

    def test_vazio_e_unicos(self):
        self.assertEqual(resumo_ids_captacao_hf182([])["pendentes"], 0)
        self.assertEqual(resumo_ids_captacao_hf182(None)["total"], 0)
        self.assertEqual(resumo_ids_captacao_hf182([{"id": "x"}, {"id": "y"}])["seguros"], 2)

    def test_aviso_e_contexto_precedem_widgets_de_edicao(self):
        fonte = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(fonte)
        self.assertIn("resumo_ids_captacao_hf182(itens, diagnostico_ids_hf181)", fonte)
        # HF217: a HF188 trocou colunas por containers. Conferir o
        # bloqueio na AST em vez de depender da posição de widgets de layout.
        arvore = ast.parse(fonte)
        bloqueios = [
            node for node in ast.walk(arvore)
            if isinstance(node, ast.If)
            and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name)
            and node.test.left.id == "situacao_id_hf181"
            and any(isinstance(op, ast.NotEq) for op in node.test.ops)
            and any(isinstance(c, ast.Constant) and c.value == "seguro"
                    for c in node.test.comparators)
        ]
        self.assertEqual(len(bloqueios), 1)
        node = bloqueios[0]
        bloqueio = ast.get_source_segment(fonte, node) or ""
        self.assertIn("Mensagem registrada:", bloqueio)
        self.assertIn("Conferir o atendimento original", bloqueio)
        self.assertTrue(any(isinstance(n, ast.Continue) for n in ast.walk(node)))
        self.assertNotIn("st.button(", bloqueio)
        self.assertNotIn("st.selectbox(", bloqueio)
        self.assertNotIn("salvar_atendimentos(", bloqueio)


if __name__ == "__main__":
    unittest.main()
