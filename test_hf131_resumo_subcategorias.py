"""HF131: resumo de pendencias por subcategoria 3D."""
import ast
import copy
from pathlib import Path
import unittest
from catalogo.catalogo_3d_central_pendencias_hf123 import (
    central_pendencias_3d, resumo_pendencias_por_subcategoria_3d
)


class TestHF131(unittest.TestCase):
    def test_agrupa_sem_perder_produtos_ou_confundir_status(self):
        modelos = [
            {"id": "a", "nome": "Chaveiro 1", "imagem_path": "a.png",
             "tempo_impressao": "30 min", "descricao": "Modelo",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": ""}},
            {"id": "b", "nome": "Chaveiro 2", "imagem_path": "b.png",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": "20"}},
            {"id": "c", "nome": "Sem classe", "imagem_path": "c.png",
             "catalogo_comercial": {"Preco": "15"}},
        ]
        catalogo = [
            {"biblioteca_3d_id": "a", "Nome": "Chaveiro 1",
             "Categoria": "IMPRESSÃO 3D", "SeloAlphaFestHF120": True,
             "Imagens": ["https://example.org/a.png"]}
        ]
        original = copy.deepcopy((modelos, catalogo))
        linhas = central_pendencias_3d(modelos, catalogo)
        resumo = resumo_pendencias_por_subcategoria_3d(linhas)
        por_nome = {x["Subcategoria"]: x for x in resumo}
        self.assertEqual(por_nome["Chaveiros"]["Produtos"], 2)
        self.assertEqual(por_nome["Chaveiros"]["Fichas incompletas"], 1)
        self.assertEqual(por_nome["Chaveiros"]["Sincronizações pendentes"], 1)
        self.assertEqual(por_nome["Sem subcategoria"]["Produtos"], 1)
        self.assertEqual(por_nome["Sem subcategoria"]["Fichas incompletas"], 1)
        self.assertEqual((modelos, catalogo), original)

    def test_vazio_e_sem_mutacao(self):
        linhas = [{"Subcategoria": "Miniaturas", "Ficha comercial": "Revisar ficha",
                   "Sincronização": "Revisar duplicidade"}]
        original = copy.deepcopy(linhas)
        self.assertEqual(resumo_pendencias_por_subcategoria_3d(None), [])
        self.assertEqual(resumo_pendencias_por_subcategoria_3d(linhas)[0]["Produtos"], 1)
        self.assertEqual(linhas, original)

    def test_interface_mostra_resumo_sem_gravar(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        a = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        b = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', a)
        bloco = src[a:b]
        self.assertIn("resumo_pendencias_por_subcategoria_3d(linhas_hf123)", bloco)
        self.assertIn('Pendências por subcategoria 3D (HF131)', bloco)
        self.assertIn('st.dataframe(resumo_subcategorias_hf131', bloco)
        self.assertNotIn('salvar_catalogo(', bloco)
        self.assertNotIn('upload_private_3d_file(', bloco)


if __name__ == "__main__":
    unittest.main()
