"""HF113: escolhas reais sem duplicidade ou alteracoes comerciais."""
import copy
import unittest
from oportunidades_3d_seletor_service import opcoes_modelos_3d

class TestHF113(unittest.TestCase):
    def test_filtra_itens_inativos_e_outros_catalogos(self):
        produtos = [
            {"Nome":"Chaveiro Garfield", "biblioteca_3d_id":"a", "Ativo":True},
            {"Nome":"Chaveiro Hulk", "biblioteca_3d_id":"b", "Ativo":True},
            {"Nome":"Chaveiro Hulk", "biblioteca_3d_id":"c", "Ativo":True},
            {"Nome":"Outro produto", "Ativo":True},
            {"Nome":"Groot 3D", "biblioteca_3d_id":"d", "Ativo":False},
        ]
        antes=copy.deepcopy(produtos)
        self.assertEqual(opcoes_modelos_3d(produtos), ["Chaveiro Garfield"])
        self.assertEqual(produtos,antes)

    def test_ambiguo_apos_normalizar(self):
        modelos=[
            {"Nome":"Chaveiro Gato Félix","biblioteca_3d_id":"a"},
            {"Nome":"Chaveiro Gato Felix","biblioteca_3d_id":"b"},
        ]
        self.assertEqual(opcoes_modelos_3d(modelos),[])

    def test_sem_produtos(self):
        self.assertEqual(opcoes_modelos_3d([]),[])

if __name__=="__main__":
    unittest.main()
