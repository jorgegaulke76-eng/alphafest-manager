"""HF111: selo com logo oficial, sem tocar no arquivo original."""
from io import BytesIO
from pathlib import Path
import unittest
from PIL import Image
from biblioteca_3d_selo_service import aplicar_selo_alphafest, origem_automatica_3d

class TestHF111(unittest.TestCase):
    def test_selo_na_copia(self):
        src = BytesIO()
        Image.new("RGB", (400,300), (240,240,240)).save(src,"PNG")
        original=src.getvalue()
        resultado = aplicar_selo_alphafest(original)
        self.assertEqual(src.getvalue(),original)
        with Image.open(BytesIO(resultado)) as final:
            self.assertEqual(final.size,(400,300))
            self.assertNotEqual(final.convert("RGB").getpixel((395,10)),(240,240,240))

    def test_automatico_e_manual(self):
        self.assertTrue(origem_automatica_3d("2026_nome_previa.png"))
        self.assertFalse(origem_automatica_3d("foto_cliente.png"))
        self.assertFalse(origem_automatica_3d("arquivo.3mf"))

    def test_logo_oficial_existe(self):
        self.assertTrue((Path(__file__).parent/"assets/mascotes/logo_wordmark_transparent.png").exists())

if __name__ == "__main__":
    unittest.main()
