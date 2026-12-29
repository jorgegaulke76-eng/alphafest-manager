"""HF103: cobertura de nomes comerciais e seguranca da automacao."""
import unittest
from catalogo.biblioteca_3d_ficha_service import ficha_sugerida, nome_comercial_sugerido, aplicar_sugestoes


class TestHF103(unittest.TestCase):
    def test_nome_de_estudio_e_personagem(self):
        dados = ficha_sugerida("Cats 3D Studio Flexi Garfield.3mf")
        self.assertEqual(dados["nome"], "Flexi Garfield")
        self.assertEqual(dados["subcategoria"], "ARTICULADOS 3D")
        self.assertIn("Garfield", dados["descricao_curta"])
        self.assertNotIn("Cats 3D Studio", dados["descricao_completa"])

    def test_regressao_chaveiro(self):
        dados = ficha_sugerida("CHAVEIRO_HARRY-POTTER.3mf")
        self.assertEqual(dados["nome"], "CHAVEIRO HARRY POTTER")
        self.assertEqual(dados["subcategoria"], "CHAVEIROS 3D")
        self.assertIn("sob encomenda", dados["descricao_completa"])

    def test_nao_inventa_dados_tecnicos(self):
        dados = ficha_sugerida("suporte-celular.stl")
        for campo in ("preco", "custo", "material", "tempo_impressao", "licenca", "dimensoes"):
            self.assertNotIn(campo, dados)

    def test_novo_arquivo_nao_sobrescreve_edicao_manual(self):
        estado = {"n": "Nome editado", "d": ""}
        campos = {"nome": "n", "descricao_curta": "d"}
        aplicar_sugestoes(estado, campos, ficha_sugerida("Hulk.stl"), "auto_")
        aplicar_sugestoes(estado, campos, ficha_sugerida("Garfield.stl"), "auto_")
        self.assertEqual(estado["n"], "Nome editado")
        self.assertIn("Garfield", estado["d"])

    def test_nome_vazio_e_prefixo(self):
        self.assertEqual(nome_comercial_sugerido(""), "")
        self.assertEqual(nome_comercial_sugerido("modelo_STL_Hulk.3mf"), "Hulk")


if __name__ == "__main__":
    unittest.main()
