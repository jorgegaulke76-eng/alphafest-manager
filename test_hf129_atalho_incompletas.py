"""HF129: atalho de fichas incompletas do Catalogo 3D."""
import ast
import copy
from pathlib import Path
import unittest
from catalogo.catalogo_3d_central_pendencias_hf123 import somente_fichas_incompletas_3d


class TestHF129(unittest.TestCase):
    def test_filtra_pendencias_comerciais_mantendo_sincronizacao(self):
        linhas = [
            {"ID": "a", "Ficha comercial": "Revisar ficha", "Prioridade": "Ficha comercial"},
            {"ID": "b", "Ficha comercial": "Revisar ficha", "Prioridade": "Sincronizacao e ficha"},
            {"ID": "c", "Ficha comercial": "Conferida / sob consulta", "Prioridade": "Sincronizacao"},
        ]
        original = copy.deepcopy(linhas)
        self.assertEqual([x["ID"] for x in somente_fichas_incompletas_3d(linhas)], ["a", "b"])
        self.assertEqual(linhas, original)
        self.assertEqual(somente_fichas_incompletas_3d(None), [])

    def test_checkbox_filtra_antes_da_selecao_de_edicao(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        a = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        b = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', a)
        bloco = src[a:b]
        self.assertIn("hf129_apenas_fichas_incompletas", bloco)
        self.assertIn("somente_fichas_incompletas_3d(linhas_visiveis_hf123)", bloco)
        self.assertLess(bloco.index("somente_fichas_incompletas_3d(linhas_visiveis_hf123)"), bloco.index("linhas_editaveis_hf124 ="))
        self.assertIn('st.session_state["_biblioteca3d_editar_id"] = escolha_hf124', bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_private_3d_file(", bloco)


if __name__ == "__main__":
    unittest.main()
