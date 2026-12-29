"""HF114: simbolo maior em qualquer imagem privada 3D, nunca no original."""
import ast
from io import BytesIO
from pathlib import Path
import unittest
from PIL import Image
from catalogo.biblioteca_3d_selo_service import aplicar_selo_alphafest

class TestHF114(unittest.TestCase):
    def test_logo_oficial_sem_wordmark_separado(self):
        fonte=Path("catalogo/biblioteca_3d_selo_service.py").read_text(encoding="utf-8")
        self.assertIn('logo_novo_alphafest.png', fonte)
        self.assertNotIn('logo_wordmark_transparent.png',fonte)
        self.assertIn('base.width * 0.40', fonte)
        self.assertIn('y_logo = -int(base.height * 0.07)', fonte)

    def test_copia_nao_altera_original(self):
        data=BytesIO()
        Image.new("RGB",(480,360),(150,160,170)).save(data,"PNG")
        original=data.getvalue()
        saida=aplicar_selo_alphafest(original)
        self.assertEqual(original,data.getvalue())
        with Image.open(BytesIO(saida)) as img:
            self.assertEqual(img.size,(480,360))
            self.assertEqual(img.size,(480,360))

    def test_simbolo_transparente_sem_placa_branca(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            logo_path = Path(tmp) / "simbolo.png"
            logo = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
            for y in range(20, 100):
                for x in range(20, 100):
                    logo.putpixel((x, y), (0, 90, 210, 255))
            logo.save(logo_path)
            original_buf = BytesIO()
            Image.new("RGB", (480, 360), (80, 95, 110)).save(original_buf, "PNG")
            original = original_buf.getvalue()
            saida = aplicar_selo_alphafest(original, logo_path=logo_path)
            self.assertEqual(original, original_buf.getvalue())
            with Image.open(BytesIO(saida)) as img:
                self.assertEqual(img.getpixel((480//2, 360//2)), (80, 95, 110))
                self.assertEqual(img.getpixel((420, 50)), (0, 90, 210))

    def test_publicacao_todos_modelos_com_imagem_privada(self):
        app=Path("app.py").read_text(encoding="utf-8")
        ast.parse(app)
        a=app.index("def _biblioteca3d_imagem_publica(")
        b=app.index("def _biblioteca3d_indice_produto_catalogo(",a)
        bloco=app[a:b]
        self.assertIn('copia = aplicar_selo_alphafest(original)', bloco)
        self.assertNotIn('origem_automatica_3d(', bloco)
        self.assertIn('SeloAlphaFestHF120',bloco)
        self.assertIn('return anteriores[0], True',bloco)
        self.assertIn('if not caminho:',bloco)
        self.assertIn('if not original:',bloco)
        self.assertNotIn('delete_private_3d_file(',bloco)
        self.assertIn('"SeloAlphaFestHF120": bool(selo_alphafest_aplicado)',app)

if __name__=="__main__":
    unittest.main()
