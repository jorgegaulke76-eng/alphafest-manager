"""HF121: testes do painel de conferencia 3D, sem escrita."""
import ast
from pathlib import Path
import unittest

from catalogo.catalogo_3d_diagnostico_hf121 import diagnosticar_catalogo_3d


class TestHF121(unittest.TestCase):
    def test_estados_sem_alterar_entradas(self):
        modelos = [
            {"id": "1", "nome": "Gato Felix", "imagem_path": "privada/felix.png"},
            {"id": "2", "nome": "Groot", "imagem_path": "privada/groot.png"},
            {"id": "3", "nome": "Sem Origem", "imagem_path": ""},
            {"id": "4", "nome": "Novo", "imagem_path": "privada/novo.png"},
        ]
        catalogo = [
            {"biblioteca_3d_id": "1", "Nome": "Gato Felix", "Categoria": "IMPRESSÃO 3D",
             "SeloAlphaFestHF120": True, "Imagens": ["https://example.com/felix.png"]},
            {"biblioteca_3d_id": "2", "Nome": "Groot", "Categoria": "IMPRESSÃO 3D",
             "SeloAlphaFestHF120": False, "Imagens": ["https://example.com/groot.png"]},
            {"biblioteca_3d_id": "3", "Nome": "Sem Origem", "Categoria": "IMPRESSÃO 3D",
             "Imagens": ["https://example.com/origem.png"]},
        ]
        import copy
        originais = copy.deepcopy((modelos, catalogo))
        linhas = diagnosticar_catalogo_3d(modelos, catalogo)
        self.assertEqual([x["Situacao"] for x in linhas], [
            "Selo HF120 registrado",
            "Pendente de sincronizacao HF120",
            "Sem origem privada para atualizar",
            "Sem vinculo oficial",
        ])
        self.assertEqual((modelos, catalogo), originais)

    def test_nome_duplicado_e_ambiguo(self):
        modelos = [{"id": "x", "nome": "Duplicado"}, {"id": "y", "nome": "duplicado"}]
        linhas = diagnosticar_catalogo_3d(modelos, [])
        self.assertTrue(all(x["Situacao"] == "Revisar duplicidade" for x in linhas))

    def test_ui_somente_leitura(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index('with st.expander("🔎 Conferência de sincronização 3D (HF121)"')
        end = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', start)
        bloco = src[start:end]
        self.assertIn("diagnosticar_catalogo_3d(", bloco)
        self.assertIn("st.dataframe(", bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_catalog_image(", bloco)


if __name__ == "__main__":
    unittest.main()
