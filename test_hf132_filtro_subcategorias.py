"""HF132: navegação do resumo de subcategorias às fichas pendentes."""
import ast
import copy
from pathlib import Path
import unittest

from catalogo.catalogo_3d_central_pendencias_hf123 import filtrar_subcategoria_pendente_3d


class TestHF132(unittest.TestCase):
    def test_subcategoria_foca_pendencias_sem_criar_duplicidade(self):
        linhas = [
            {"ID": "a", "Subcategoria": "Chaveiros", "Prioridade": "Ficha comercial"},
            {"ID": "b", "Subcategoria": "Chaveiros", "Prioridade": "Sem pendencia obrigatoria"},
            {"ID": "c", "Subcategoria": "Miniaturas", "Prioridade": "Sincronizacao"},
            {"ID": "d", "Subcategoria": "Sem subcategoria", "Prioridade": "Sincronizacao e ficha"},
        ]
        original = copy.deepcopy(linhas)
        self.assertEqual(
            [x["ID"] for x in filtrar_subcategoria_pendente_3d(linhas, "Chaveiros")], ["a"]
        )
        self.assertEqual(
            [x["ID"] for x in filtrar_subcategoria_pendente_3d(linhas, "Sem subcategoria")], ["d"]
        )
        self.assertEqual(
            [x["ID"] for x in filtrar_subcategoria_pendente_3d(linhas, "Todas", False)],
            ["a", "b", "c", "d"],
        )
        self.assertEqual(linhas, original)
        self.assertEqual(filtrar_subcategoria_pendente_3d(None), [])

    def test_integracao_ui_usa_editor_hf124_sem_gravar(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        a = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        b = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', a)
        bloco = src[a:b]
        self.assertIn("hf132_subcategoria_pendencias", bloco)
        self.assertIn('item["Subcategoria"] for item in resumo_subcategorias_hf131', bloco)
        self.assertIn("filtrar_subcategoria_pendente_3d(", bloco)
        self.assertLess(bloco.index("filtrar_subcategoria_pendente_3d("), bloco.index("linhas_editaveis_hf124 ="))
        self.assertIn('st.session_state["_biblioteca3d_editar_id"] = escolha_hf124', bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_private_3d_file(", bloco)


if __name__ == "__main__":
    unittest.main()
