"""HF176: comparacao controlada sem rede ou dados privados."""
import unittest
from backup.benchmark_zip_hf176 import comparar_zip_hf176, entradas_sinteticas_hf176


class BenchmarkHF176(unittest.TestCase):
    def test_amostra_e_deterministica(self):
        self.assertEqual(entradas_sinteticas_hf176(numero=2, tamanho_bruto=2048),
                         entradas_sinteticas_hf176(numero=2, tamanho_bruto=2048))

    def test_preserva_arquivos_e_sinaliza_limites(self):
        dados = comparar_zip_hf176(repeticoes=2, numero=2, tamanho_bruto=2048)
        self.assertTrue(dados["conteudo_preservado"])
        self.assertFalse(dados["dados_reais"])
        self.assertFalse(dados["medicao_site_publicado"])
        self.assertFalse(dados["houve_deploy"])
        self.assertEqual(dados["amostras_imagens"], 2)
        self.assertEqual(dados["repeticoes"], 2)
        self.assertGreater(dados["zip_antes_bytes"], 0)
        self.assertGreater(dados["zip_depois_bytes"], 0)

    def test_parametros_inseguros_rejeitados(self):
        for kwargs in ({"repeticoes": 0}, {"repeticoes": 11}, {"numero": 0},
                       {"numero": 31}, {"tamanho_bruto": 1},
                       {"tamanho_bruto": 3 * 1024 * 1024},
                       {"repeticoes": True}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                comparar_zip_hf176(**kwargs)


if __name__ == "__main__":
    unittest.main()
