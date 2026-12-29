"""HF105: priorizacao de miniaturas reais e limites de imagem."""
import io
import unittest
from zipfile import ZipFile
from PIL import Image
from catalogo.biblioteca_3d_previa_service import gerar_previa_arquivo_3d


def png(color, size=(80, 80)):
    output = io.BytesIO()
    Image.new("RGB", size, color).save(output, "PNG")
    return output.getvalue()


class TestHF105Preview(unittest.TestCase):
    def test_prioriza_capa_ao_inves_da_placa(self):
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as z:
            z.writestr("Metadata/plate_1.png", png((0, 0, 255)))
            z.writestr("Metadata/cover.png", png((255, 0, 0)))
        data = gerar_previa_arquivo_3d("produto.3mf", buffer.getvalue())
        with Image.open(io.BytesIO(data)) as img:
            self.assertEqual(img.convert("RGB").getpixel((5, 5)), (255, 0, 0))

    def test_pula_miniatura_muito_pequena(self):
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as z:
            z.writestr("Metadata/cover.png", png((255, 0, 0), (20, 20)))
            z.writestr("Metadata/plate_1.png", png((0, 0, 255)))
        data = gerar_previa_arquivo_3d("produto.3mf", buffer.getvalue())
        with Image.open(io.BytesIO(data)) as img:
            self.assertEqual(img.convert("RGB").getpixel((5, 5)), (0, 0, 255))


if __name__ == "__main__":
    unittest.main()
