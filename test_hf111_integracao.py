"""HF111: selo somente na copia exibida e no catalogo publico."""
import ast
from pathlib import Path
import unittest

class TestHF111Integracao(unittest.TestCase):
    def test_geracao_e_sync_sem_alterar_3mf(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index("def _biblioteca3d_imagem_publica(")
        end = src.index("def _biblioteca3d_indice_produto_catalogo(", start)
        bloco = src[start:end]
        self.assertIn('origem_automatica_3d(caminho)', bloco)
        self.assertIn('dados = aplicar_selo_alphafest(dados)', bloco)
        self.assertIn('SeloAlphaFestHF111', bloco)
        self.assertIn('return (anteriores[0] if anteriores else refs[0]), True', bloco)
        self.assertNotIn('delete_private_3d_file(', bloco)
        self.assertIn('"SeloAlphaFestHF111": bool(selo_alphafest_aplicado)', src)
        self.assertIn('bi1.image(imagem_exibicao_b3d, width="stretch")', src)

    def test_marca_nao_afeta_upload_original(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        inicio = src.index('imagem_path_b3d = upload_private_3d_file(')
        bloco = src[inicio:inicio+600]
        self.assertIn("imagem_para_upload_b3d", bloco)
        self.assertIn("arquivo_b3d", bloco)
        self.assertNotIn("aplicar_selo_alphafest", bloco)

if __name__ == "__main__":
    unittest.main()
