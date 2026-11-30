"""HF117: selo novo deve ser aplicado uma vez ao ressincronizar, preservando fotos antigas se falhar."""
import ast
from pathlib import Path
import unittest

class TestHF117(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(cls.src)
        start = cls.src.index("def _biblioteca3d_imagem_publica(")
        end = cls.src.index("def _biblioteca3d_indice_produto_catalogo(", start)
        cls.sync = cls.src[start:end]

    def test_hf114_nao_impede_ressincronizacao_hf116(self):
        self.assertIn('if existente.get("SeloAlphaFestHF120") and anteriores:', self.sync)
        self.assertNotIn('if existente.get("SeloAlphaFestHF114") and anteriores:', self.sync)
        self.assertIn('_alphafest_hf120.png', self.sync)

    def test_mantem_imagem_antiga_se_nao_ha_original(self):
        self.assertIn('return (refs[0] if refs else ""), False', self.sync)
        self.assertIn('return (url, True) if url else ((refs[0] if refs else ""), False)', self.sync)

    def test_marcador_gravado_so_depois_de_upload_bem_sucedido(self):
        self.assertIn('"SeloAlphaFestHF120": bool(selo_alphafest_aplicado)', self.src)
        self.assertIn('copia = aplicar_selo_alphafest(original)', self.sync)
        self.assertNotIn('delete_private_3d_file(', self.sync)

if __name__ == "__main__":
    unittest.main()
