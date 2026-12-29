"""HF122: verificacoes sem escrita para fichas comerciais 3D."""
import ast
import copy
from pathlib import Path
import unittest

from catalogo.catalogo_3d_conferencia_comercial_hf122 import diagnosticar_fichas_3d


class TestHF122(unittest.TestCase):
    def test_preco_sob_consulta_e_tempo_pendente(self):
        modelos = [
            {"nome": "Gato Felix", "imagem_path": "origem/felix.png", "descricao": "Chaveiro",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": "", "TempoProducao": ""}},
            {"nome": "Groot", "imagem_path": "origem/groot.png",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": "4,00",
                                   "TempoProducao": "2 h", "DescricaoCurta": "Modelo impresso"}},
        ]
        anterior = copy.deepcopy(modelos)
        linhas = diagnosticar_fichas_3d(modelos)
        self.assertEqual(linhas[0]["Preço"], "Sob consulta")
        self.assertEqual(linhas[0]["Situação comercial"], "Revisar ficha")
        self.assertIn("Tempo não informado", linhas[0]["Pendências"])
        self.assertEqual(linhas[1]["Situação comercial"], "Conferida")
        self.assertEqual(modelos, anterior)

    def test_preco_sob_consulta_nao_e_falha_isolada(self):
        modelos = [{"nome": "Modelo", "imagem_publica": "https://example.org/img.png",
                   "descricao": "Miniatura", "tempo_impressao": "30 min",
                   "catalogo_comercial": {"Subcategoria": "Modelos", "Preco": ""}}]
        linha = diagnosticar_fichas_3d(modelos)[0]
        self.assertEqual(linha["Situação comercial"], "Conferida / sob consulta")

    def test_imagens_texto_nao_quebram_analise(self):
        modelos = [{"nome": "Modelo", "catalogo_comercial": {"Imagens": "https://example.org/img.png"}}]
        self.assertNotIn("Sem imagem cadastrada", diagnosticar_fichas_3d(modelos)[0]["Pendências"])

    def test_painel_somente_leitura(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index('with st.expander("🧾 Conferência comercial 3D (HF122)"')
        end = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', start)
        bloco = src[start:end]
        self.assertIn("diagnosticar_fichas_3d(", bloco)
        self.assertIn("st.dataframe(", bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_catalog_image(", bloco)


if __name__ == "__main__":
    unittest.main()
