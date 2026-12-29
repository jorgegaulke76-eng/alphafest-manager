"""HF123: testes da central de pendencias, sem efeitos colaterais."""
import ast
import copy
from pathlib import Path
import unittest

from catalogo.catalogo_3d_central_pendencias_hf123 import central_pendencias_3d, filtrar_pendencias_3d


class TestHF123(unittest.TestCase):
    def test_consolida_estados_sem_mudar_entradas(self):
        modelos = [
            {"id": "a", "nome": "Gato Felix", "imagem_path": "privada/felix.png",
             "descricao": "Chaveiro", "tempo_impressao": "45 min",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": ""}},
            {"id": "b", "nome": "Groot", "imagem_path": "privada/groot.png",
             "catalogo_comercial": {"Preco": "4,00"}},
            {"id": "c", "nome": "Harry", "imagem_path": "privada/harry.png",
             "descricao": "Chaveiro", "tempo_impressao": "60 min",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": "5,00"}},
        ]
        catalogo = [
            {"biblioteca_3d_id": "a", "Nome": "Gato Felix", "Categoria": "IMPRESSÃO 3D",
             "SeloAlphaFestHF120": True, "Imagens": ["https://example.org/felix.png"]},
            {"biblioteca_3d_id": "c", "Nome": "Harry", "Categoria": "IMPRESSÃO 3D",
             "SeloAlphaFestHF120": False, "Imagens": ["https://example.org/harry.png"]},
        ]
        antigo = copy.deepcopy((modelos, catalogo))
        linhas = central_pendencias_3d(modelos, catalogo)
        self.assertEqual([x["Prioridade"] for x in linhas],
                         ["Sem pendencia obrigatoria", "Sincronizacao e ficha", "Sincronizacao"])
        self.assertEqual((modelos, catalogo), antigo)
        self.assertEqual([x["ID"] for x in filtrar_pendencias_3d(linhas, "Sincronizacao")], ["c"])
        self.assertEqual([x["ID"] for x in filtrar_pendencias_3d(linhas, "Todas", "GROOT")], ["b"])

    def test_nomes_duplicados_nao_se_cruzam(self):
        modelos = [
            {"id": "x", "nome": "Igual", "imagem_path": "1"},
            {"id": "y", "nome": "Igual", "imagem_path": "2"},
        ]
        linhas = central_pendencias_3d(modelos, [])
        self.assertEqual([x["ID"] for x in linhas], ["x", "y"])
        self.assertTrue(all(x["Sincronização"] == "Revisar duplicidade" for x in linhas))

    def test_ui_nao_grava(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        a = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        b = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', a)
        bloco = src[a:b]
        self.assertIn("central_pendencias_3d(", bloco)
        self.assertIn("filtrar_pendencias_3d(", bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_catalog_image(", bloco)


if __name__ == "__main__":
    unittest.main()
