"""HF108: simulador e inserido fora do formulario 3D, sem gravar dados."""
import ast
from pathlib import Path
import unittest


class TestHF108(unittest.TestCase):
    def test_integracao_antes_do_formulario(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index('from catalogo.biblioteca_3d_simulador_ui import renderizar_simulador_3d as _b3d_renderizar_simulador')
        call = src.index('_b3d_renderizar_simulador(st)', start)
        expander = src.index('with st.expander("➕ Salvar novo modelo 3D"', call)
        form = src.index('with st.form("biblioteca_3d_novo_form"', expander)
        self.assertLess(start, call)
        self.assertLess(call, expander)
        self.assertLess(expander, form)
        self.assertEqual(src.count('_b3d_renderizar_simulador(st)'), 1)
        self.assertIn('on_change=_b3d_ao_trocar_modelo', src[expander:form])

    def test_componente_independente_sem_salvamento(self):
        src = (Path(__file__).parent / "catalogo" / "catalogo/biblioteca_3d_simulador_ui.py").read_text(encoding="utf-8")
        self.assertIn('st.form("hf107_simulador_custo_3d")', src)
        self.assertNotIn('save_document(', src)
        self.assertNotIn('upload_private', src)


if __name__ == "__main__":
    unittest.main()
