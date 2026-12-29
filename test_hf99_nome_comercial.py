"""HF99: atualizacao explicita das sugestoes pelo nome comercial."""
import ast
from pathlib import Path
import unittest
from catalogo.biblioteca_3d_ficha_service import ficha_sugerida, aplicar_sugestoes


class TestHF99NomeComercial(unittest.TestCase):
    def test_nome_comercial_muda_sugestoes_automaticas(self):
        estado={"n":"Chaveiro Harry Potter","curta":"Antiga","completa":"Texto manual","tags":"antigas","auto_descricao_curta":"Antiga","auto_palavras_chave":"antigas"}
        campos={"descricao_curta":"curta","descricao_completa":"completa","palavras_chave":"tags"}
        aplicar_sugestoes(estado,campos,ficha_sugerida(estado["n"]),"auto_")
        self.assertIn("Chaveiro Harry Potter",estado["curta"])
        self.assertIn("harry",estado["tags"])
        self.assertEqual(estado["completa"],"Texto manual")
        self.assertEqual(estado["n"],"Chaveiro Harry Potter")

    def test_callback_antes_do_formulario(self):
        src=Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        pos=src.index('def _b3d_atualizar_sugestoes_nome_comercial():')
        form=src.index('with st.form("biblioteca_3d_novo_form"',pos)
        botao=src.index('"✨ Atualizar sugestões com nome comercial"',form)
        self.assertLess(pos,form)
        self.assertIn('on_click=_b3d_atualizar_sugestoes_nome_comercial',src[botao:botao+220])
        self.assertIn('if campo != "nome"',src[pos:form])
        self.assertIn('_b3d_aplicar_sugestoes(',src[pos:form])
        self.assertIn('st.session_state[_auto_key_b3d]',src[pos:form])


if __name__=="__main__":
    unittest.main()
