"""HF127: testes dos indicadores consolidados do Catalogo 3D."""
import copy
import unittest
from catalogo.catalogo_3d_central_pendencias_hf123 import (
    central_pendencias_3d, indicadores_central_3d
)


class TestHF127(unittest.TestCase):
    def test_indicadores_distinguem_ficha_de_sincronizacao(self):
        modelos = [
            {"id": "a", "nome": "A", "imagem_path": "a.png",
             "descricao": "Chaveiro", "tempo_impressao": "40 min",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": ""}},
            {"id": "b", "nome": "B", "imagem_path": "b.png",
             "catalogo_comercial": {"Preco": "15"}},
            {"id": "c", "nome": "C", "imagem_path": "c.png",
             "descricao": "Miniatura", "tempo_impressao": "1 h",
             "catalogo_comercial": {"Subcategoria": "Miniaturas", "Preco": "20"}},
        ]
        catalogo = [
            {"biblioteca_3d_id": "a", "Nome": "A", "Categoria": "IMPRESSÃO 3D",
             "SeloAlphaFestHF120": True, "Imagens": ["https://example.org/a.png"]},
            {"biblioteca_3d_id": "c", "Nome": "C", "Categoria": "IMPRESSÃO 3D",
             "SeloAlphaFestHF120": True, "Imagens": ["https://example.org/c.png"]},
        ]
        antes = copy.deepcopy((modelos, catalogo))
        linhas = central_pendencias_3d(modelos, catalogo)
        resumo = indicadores_central_3d(linhas)
        self.assertEqual(resumo, {
            "Total de produtos 3D": 3,
            "Fichas completas": 2,
            "Fichas incompletas": 1,
            "Sincronizações pendentes": 1,
        })
        self.assertEqual((modelos, catalogo), antes)
        self.assertEqual(linhas[0]["Preço"], "Sob consulta")

    def test_vazio_e_argumentos_invalidos(self):
        vazio = indicadores_central_3d(None)
        self.assertTrue(all(v == 0 for v in vazio.values()))
        self.assertEqual(vazio, indicadores_central_3d([None, 10]))

    def test_nao_muta_linhas(self):
        linhas = [
            {"Ficha comercial": "Revisar ficha",
             "Sincronização": "Selo HF120 registrado"},
            {"Ficha comercial": "Conferida / sob consulta",
             "Sincronização": "Não sincronizado"},
        ]
        original = copy.deepcopy(linhas)
        resumo = indicadores_central_3d(linhas)
        self.assertEqual(resumo["Fichas incompletas"], 1)
        self.assertEqual(resumo["Sincronizações pendentes"], 1)
        self.assertEqual(linhas, original)


if __name__ == "__main__":
    unittest.main()
