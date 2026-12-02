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
        fonte = Path("central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(fonte)
        self.assertIn("resumo_ids_captacao_hf182(itens, diagnostico_ids_hf181)", fonte)
        inicio = fonte.index('if situacao_id_hf181 != "seguro":')
        fim = fonte.index('esq, dir_ = st.columns([2, 1])', inicio)
        bloqueio = fonte[inicio:fim]
        self.assertIn("Mensagem registrada:", bloqueio)
        self.assertIn("Conferir o atendimento original", bloqueio)
        self.assertIn("continue", bloqueio)
        self.assertNotIn("st.button(", bloqueio)
        self.assertNotIn("st.selectbox(", bloqueio)
        self.assertNotIn("salvar_atendimentos(", bloqueio)


if __name__ == "__main__":
    unittest.main()
