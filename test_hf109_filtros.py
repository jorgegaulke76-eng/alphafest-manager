"""HF109: filtros preservam acervo e privacidade."""
import unittest
from catalogo.biblioteca_3d_filtros_service import filtrar_acervo_3d, opcoes_subcategorias, opcoes_formatos


class TestHF109(unittest.TestCase):
    def setUp(self):
        self.modelos = [
            {"id": "a", "nome": "Garfield articulado", "arquivo_nome": "garfield.3mf",
             "catalogo_comercial": {"Subcategoria": "ARTICULADOS 3D", "PalavrasChave": "gato, flexi", "PublicarSite": True}},
            {"id": "b", "nome": "Chaveiro Hulk", "arquivo_nome": "hulk.stl",
             "catalogo_comercial": {"Subcategoria": "CHAVEIROS 3D", "PublicarSite": False}},
        ]

    def test_busca_sem_acentos_e_tags(self):
        self.assertEqual([x["id"] for x in filtrar_acervo_3d(self.modelos, "GATO")], ["a"])
        self.assertEqual([x["id"] for x in filtrar_acervo_3d(self.modelos, "garfield articulado")], ["a"])

    def test_filtros_combinados(self):
        out = filtrar_acervo_3d(self.modelos, formato="3mf", subcategoria="ARTICULADOS 3D", publicacao="Publicar no site")
        self.assertEqual([x["id"] for x in out], ["a"])
        self.assertEqual(filtrar_acervo_3d(self.modelos, formato="stl", publicacao="Publicar no site"), [])

    def test_nao_modifica_modelos(self):
        import copy
        original = copy.deepcopy(self.modelos)
        filtrar_acervo_3d(self.modelos, termo="HULK")
        self.assertEqual(self.modelos, original)

    def test_opcoes(self):
        self.assertEqual(opcoes_formatos(self.modelos), ["3mf", "stl"])
        self.assertEqual(opcoes_subcategorias(self.modelos), ["ARTICULADOS 3D", "CHAVEIROS 3D"])


if __name__ == "__main__":
    unittest.main()
