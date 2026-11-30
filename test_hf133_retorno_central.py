"""HF133: retorno seguro a Central apos salvar ou fechar o editor 3D."""
import ast
from pathlib import Path
import unittest


class TestHF133(unittest.TestCase):
    def test_navegacao_e_aviso_sem_alterar_gravacao(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        central = src.index('with st.expander(\n                "📋 Central de Pendências do Catálogo 3D (HF123)"')
        fim_central = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', central)
        trecho_central = src[central:fim_central]
        self.assertIn('expanded=bool(st.session_state.get("_biblioteca3d_retornar_central_hf133", False))', trecho_central)
        self.assertIn('st.session_state.pop("_biblioteca3d_aviso_retorno_hf133", None)', trecho_central)
        self.assertIn('st.info(aviso_retorno_hf133)', trecho_central)
        self.assertIn('st.session_state["_biblioteca3d_editar_id"] = escolha_hf124', trecho_central)
        self.assertIn('st.session_state["_biblioteca3d_retornar_central_hf133"] = True', trecho_central)
        self.assertNotIn("salvar_catalogo(", trecho_central)

    def test_fechar_nao_alega_salvamento(self):
        src = Path("app.py").read_text(encoding="utf-8")
        a = src.index("if cancelar_ed_b3d:")
        b = src.index("if salvar_ed_b3d:", a)
        fechar = src[a:b]
        self.assertIn('st.session_state.pop("_biblioteca3d_editar_id", None)', fechar)
        self.assertIn('"nenhuma alteração deste formulário foi salva."', fechar)
        self.assertNotIn("save_document(", fechar)
        self.assertNotIn("salvar_catalogo(", fechar)
        self.assertIn("st.rerun()", fechar)

    def test_sucesso_apenas_apos_confirmacao_de_gravacao(self):
        src = Path("app.py").read_text(encoding="utf-8")
        a = src.index('if save_document("biblioteca_3d_db", _lista_ed_b3d, ARQUIVO_BIBLIOTECA_3D):')
        b = src.index("if publicar_b3d:", a)
        salvar = src[a:b]
        pos_confirmacao = salvar.index("if _ok_cat_ed_b3d and salvar_catalogo(_cat_ed_b3d):")
        pos_retorno = salvar.index('st.session_state["_biblioteca3d_aviso_retorno_hf133"]')
        self.assertLess(pos_confirmacao, pos_retorno)
        self.assertIn("Produto 3D salvo e espelhado no catálogo.", salvar)
        self.assertIn("st.rerun()", salvar)
        self.assertIn("O Catálogo 3D foi salvo, mas o espelho comercial não pôde ser atualizado", salvar)


if __name__ == "__main__":
    unittest.main()
