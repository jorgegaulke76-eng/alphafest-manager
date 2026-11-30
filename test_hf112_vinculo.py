"""HF112: apenas produtos 3D do Catalogo Oficial sem correspondencias vagas."""
import unittest
from oportunidades_3d_vinculo_service import encontrar_produto_3d_exato


class TestHF112(unittest.TestCase):
    def setUp(self):
        self.catalogo = [
            {"Nome": "Chaveiro Garfield", "biblioteca_3d_id": "3d-a",
             "Aliases": ["Garfield 3D"], "Preco": "12,00", "Ativo": True,
             "Subcategoria": "CHAVEIROS 3D", "PublicarSite": True},
            {"Nome": "Chaveiro Hulk", "biblioteca_3d_id": "3d-b", "Ativo": True},
            {"Nome": "Garfield decorativo", "Ativo": True},
        ]

    def test_nome_ou_alias_exato(self):
        self.assertEqual(encontrar_produto_3d_exato("CHAVEIRO GARFIELD", self.catalogo)["biblioteca_3d_id"], "3d-a")
        self.assertEqual(encontrar_produto_3d_exato("garfield 3d", self.catalogo)["biblioteca_3d_id"], "3d-a")

    def test_sem_correspondencia_fuzzy(self):
        self.assertIsNone(encontrar_produto_3d_exato("Garfield", self.catalogo))
        self.assertIsNone(encontrar_produto_3d_exato("quero um Garfield", self.catalogo))

    def test_ambiguo_e_inativo(self):
        duplicado = dict(self.catalogo[0], biblioteca_3d_id="3d-c")
        self.assertIsNone(encontrar_produto_3d_exato("Chaveiro Garfield", self.catalogo+[duplicado]))
        self.assertIsNone(encontrar_produto_3d_exato("Chaveiro Garfield", [dict(self.catalogo[0], Ativo=False)]))

    def test_sem_mutacao(self):
        import copy
        original = copy.deepcopy(self.catalogo)
        encontrar_produto_3d_exato("Garfield 3D", self.catalogo)
        self.assertEqual(original, self.catalogo)


if __name__ == "__main__":
    unittest.main()
