"""HF110: inspecao de prontidao sem inferir vendas reais."""
import copy
import unittest
from catalogo.biblioteca_3d_prontidao_service import avaliar_modelo_3d, resumir_prontidao_3d

class TestHF110(unittest.TestCase):
    def test_campos_sem_preco_nao_se_tornam_venda(self):
        m = {"id": "a", "nome": "Garfield", "arquivo_path": "privado/a.3mf",
             "imagem_path": "privado/a.png", "descricao": "Articulado",
             "catalogo_comercial": {"PublicarSite": True}}
        antes = copy.deepcopy(m)
        item = avaliar_modelo_3d(m)
        self.assertIn("preco a confirmar", item["pendencias"])
        self.assertFalse(item["completo_para_conferencia"])
        self.assertEqual(m, antes)

    def test_completo_ainda_e_apenas_conferencia(self):
        m = {"nome": "Chaveiro", "arquivo_path": "arquivo.stl",
             "imagem_path": "imagem.png", "descricao": "Personalizado",
             "catalogo_comercial": {"Preco": "20,00", "PublicarSite": False}}
        r = resumir_prontidao_3d([m])
        self.assertEqual(r["completos"], 1)
        self.assertEqual(r["indicados_publicacao"], 0)
        self.assertNotIn("vendas", r)
        self.assertNotIn("leads", r)

    def test_vazio(self):
        self.assertEqual(resumir_prontidao_3d([])["total"], 0)

if __name__ == "__main__":
    unittest.main()
