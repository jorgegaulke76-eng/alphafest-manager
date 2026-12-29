"""HF93 — valida a prévia local antes de gravar no Catálogo 3D."""
import ast
from pathlib import Path
import unittest

from catalogo.biblioteca_3d_previa_service import criar_upload_previa_3d
from test_biblioteca_3d_previa import stl_binario, arquivo_3mf

APP = Path(__file__).with_name("app.py")


class TestHF93PreviaAntesDeSalvar(unittest.TestCase):
    def test_preview_stl_e_3mf_produz_png_local(self):
        for name, data in (("modelo.stl", stl_binario()), ("modelo.3mf", arquivo_3mf(thumbnail=True))):
            with self.subTest(name=name):
                upload = criar_upload_previa_3d(name, data)
                self.assertEqual(upload.type, "image/png")
                self.assertTrue(bytes(upload.getbuffer()).startswith(bytes((137, 80, 78, 71, 13, 10, 26, 10))))

    def test_acao_de_visualizar_nao_chama_persistencia(self):
        src = APP.read_text(encoding="utf-8")
        start = src.index("            if visualizar_b3d:")
        end = src.index("            if salvar_b3d:", start)
        preview = src[start:end]
        self.assertIn("_b3d_criar_upload_previa(", preview)
        self.assertIn("imagem_b3d is not None", preview)
        self.assertNotIn("save_document(", preview)
        self.assertNotIn("upload_private_3d_file(", preview)
        self.assertNotIn("upload_catalog_image(", preview)
        self.assertNotIn("salvar_catalogo(", preview)

    def test_botao_visualizar_dentro_do_formulario_e_sintaxe(self):
        src = APP.read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index('with st.form("biblioteca_3d_novo_form"')
        preview = src.index('visualizar_b3d = st.form_submit_button(', start)
        save = src.index('salvar_b3d = st.form_submit_button(', preview)
        self.assertLess(preview, save)
        self.assertIn("Nenhum arquivo foi salvo ou enviado.", src)


if __name__ == "__main__":
    unittest.main()
