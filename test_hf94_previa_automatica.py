"""HF94: miniatura no rerun do uploader, sem gravacao automatica."""
import ast
from pathlib import Path
import unittest

APP = Path(__file__).with_name("app.py")


class TestHF94PreviaAutomatica(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = APP.read_text(encoding="utf-8")
        ast.parse(cls.src)

    def test_uploaders_antes_do_formulario(self):
        src = self.src
        anchor = src.index('with st.expander("➕ Salvar novo modelo 3D"')
        form = src.index('with st.form("biblioteca_3d_novo_form"', anchor)
        image = src.index('imagem_b3d = bc1.file_uploader(', anchor)
        model = src.index('arquivo_b3d = bc2.file_uploader(', anchor)
        preview = src.index('if arquivo_b3d is not None or imagem_b3d is not None:', anchor)
        self.assertLess(image, form)
        self.assertLess(model, form)
        self.assertLess(preview, form)

    def test_previa_automatica_nao_persiste(self):
        src = self.src
        start = src.index('if arquivo_b3d is not None or imagem_b3d is not None:')
        end = src.index('with st.form("biblioteca_3d_novo_form"', start)
        block = src[start:end]
        self.assertIn('_b3d_criar_upload_previa(', block)
        self.assertIn('imagem_b3d is not None', block)
        self.assertIn('endswith((".stl", ".3mf"))', block)
        for forbidden in ('save_document(', 'upload_private_3d_file(', 'upload_catalog_image(', 'salvar_catalogo('):
            self.assertNotIn(forbidden, block)

    def test_salvar_continua_acao_independente(self):
        src = self.src
        form = src.index('with st.form("biblioteca_3d_novo_form"')
        preview = src.index('visualizar_b3d = st.form_submit_button(', form)
        save = src.index('salvar_b3d = st.form_submit_button(', preview)
        persist = src.index('if salvar_b3d:', save)
        self.assertLess(form, preview)
        self.assertLess(preview, save)
        self.assertLess(save, persist)


if __name__ == "__main__":
    unittest.main()
