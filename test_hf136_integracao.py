"""HF136: coluna de orientacoes visivel no fluxo real da Central 3D."""
import copy
import unittest
from catalogo.catalogo_3d_central_pendencias_hf123 import (
    central_pendencias_3d, filtrar_pendencias_3d, ordenar_pendencias_por_urgencia_3d,
)


class TestHF136Integracao(unittest.TestCase):
    def test_coluna_aparece_na_listagem_filtros_e_ordenacao(self):
        modelos = [
            {"id": "a", "nome": "Produto A", "imagem_path": "a.png",
             "descricao": "Descricao A", "tempo_impressao": "45 min",
             "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": ""}},
            {"id": "b", "nome": "Produto B", "imagem_path": "b.png",
             "catalogo_comercial": {"Preco": "10"}},
        ]
        catalogo = [
            {"biblioteca_3d_id": "a", "Nome": "Produto A", "Categoria": "IMPRESSAO 3D",
             "SeloAlphaFestHF120": True, "Imagens": ["https://example.org/a.png"]},
        ]
        original = copy.deepcopy((modelos, catalogo))
        linhas = central_pendencias_3d(modelos, catalogo)
        self.assertEqual(len(linhas), 2)
        self.assertIn("O que falta corrigir HF136", linhas[0])
        self.assertEqual(linhas[0]["O que falta corrigir HF136"], "Sem pendencias obrigatorias")
        self.assertIn("Descrição pendente", linhas[1]["O que falta corrigir HF136"])
        self.assertIn("vinculo ao catalogo oficial", linhas[1]["O que falta corrigir HF136"])
        filtradas = filtrar_pendencias_3d(linhas, "Sincronizacao e ficha")
        self.assertEqual(len(filtradas), 1)
        self.assertIn("O que falta corrigir HF136", ordenar_pendencias_por_urgencia_3d(filtradas)[0])
        self.assertEqual((modelos, catalogo), original)


if __name__ == "__main__":
    unittest.main()
