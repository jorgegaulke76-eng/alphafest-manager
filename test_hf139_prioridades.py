"""HF139: painel de prioridades sem mutacao e sem falsas promessas."""
import copy
import unittest
from unittest.mock import MagicMock

from catalogo.catalogo_3d_prioridades_hf139 import prioridades_subcategorias_hf139
from catalogo.catalogo_3d_prioridades_ui_hf139 import mostrar_prioridades_hf139


class TestHF139(unittest.TestCase):
    def test_ordem_por_pendentes_e_depois_combinados(self):
        linhas = [
            {"Subcategoria": "A", "Produtos": 10, "Produtos pendentes": 3,
             "Ficha e sincronização pendentes": 1, "Apenas ficha pendente": 2,
             "Apenas sincronização pendente": 0, "Produtos conferidos": 7, "Conclusão (%)": 70.0},
            {"Subcategoria": "B", "Produtos": 4, "Produtos pendentes": 3,
             "Ficha e sincronização pendentes": 2, "Apenas ficha pendente": 0,
             "Apenas sincronização pendente": 1, "Produtos conferidos": 1, "Conclusão (%)": 25.0},
            {"Subcategoria": "C", "Produtos": 2, "Produtos pendentes": 1,
             "Produtos conferidos": 1, "Conclusão (%)": 50.0},
            {"Subcategoria": "D", "Produtos": 5, "Produtos pendentes": 0,
             "Produtos conferidos": 5, "Conclusão (%)": 100.0},
        ]
        antes = copy.deepcopy(linhas)
        saida = prioridades_subcategorias_hf139(linhas)
        self.assertEqual([x["Subcategoria"] for x in saida], ["B", "A", "C"])
        self.assertEqual([x["Prioridade de revisão"] for x in saida], [1, 2, 3])
        self.assertEqual(linhas, antes)

    def test_vazio_e_invalidos(self):
        self.assertEqual(prioridades_subcategorias_hf139(None), [])
        self.assertEqual(prioridades_subcategorias_hf139([None, 1, {"Produtos pendentes": "x"}]), [])

    def test_painel_nao_salva_e_mostra_resultados(self):
        st = MagicMock()
        linhas = [{"Subcategoria": "Chaveiros", "Produtos": 2, "Produtos pendentes": 1}]
        res = mostrar_prioridades_hf139(st, linhas)
        self.assertEqual(len(res), 1)
        st.dataframe.assert_called_once()
        st.button.assert_not_called()
        st.progress.assert_not_called()

    def test_sem_pendencias(self):
        st = MagicMock()
        self.assertEqual(mostrar_prioridades_hf139(st, []), [])
        st.info.assert_called_once()


if __name__ == "__main__":
    unittest.main()
