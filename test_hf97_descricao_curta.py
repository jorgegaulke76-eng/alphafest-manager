"""HF97: descricoes sugeridas sem IA, sem sobrescrever edicao manual."""
from pathlib import Path
import ast
import unittest
from catalogo.biblioteca_3d_descricao_service import nome_do_modelo, sugerir_descricao_curta


class TestHF97Descricao(unittest.TestCase):
    def test_nome_arquivo_e_chaveiro(self):
        self.assertEqual(nome_do_modelo("CHAVEIRO_HARRY-POTTER.3mf"), "CHAVEIRO HARRY POTTER")
        texto = sugerir_descricao_curta("CHAVEIRO_HARRY-POTTER.3mf")
        self.assertIn("CHAVEIRO HARRY POTTER", texto)
        self.assertIn("impressao 3D", texto)
        self.assertNotIn("PLA", texto)

    def test_nome_vazio(self):
        self.assertEqual(sugerir_descricao_curta(""), "")

    def test_descricao_conservadora(self):
        texto = sugerir_descricao_curta("suporte-celular.stl")
        self.assertIn("suporte celular", texto)
        self.assertNotIn("resistente", texto)
        self.assertNotIn("10 cm", texto)

    def test_integracao_formulario_e_estado(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        anchor = src.index('with st.expander("➕ Salvar novo modelo 3D"')
        form = src.index('with st.form("biblioteca_3d_novo_form"', anchor)
        logic = src.index('_b3d_arquivo_assinatura = (', anchor)
        area = src.index('descricao_curta_b3d = nc2_b3d.text_area(', form)
        self.assertLess(logic, form)
        self.assertLess(form, area)
        self.assertIn('key=_desc_key_b3d', src[area:area+400])
        self.assertIn('_b3d_aplicar_sugestoes(', src[logic:form])
        self.assertIn('if (not str(descricao_curta_b3d or "").strip()', src)



if __name__ == "__main__":
    unittest.main()
