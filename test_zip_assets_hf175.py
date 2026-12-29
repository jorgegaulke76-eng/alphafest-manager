"""HF175: comprovar bytes, método ZIP e compatibilidade do pacote."""
import base64
import io
import unittest
import zipfile
from PIL import Image
from zip_assets_hf175 import escrever_asset_zip_hf175
from site_alphafest.site_production_service import gerar_pacote_producao
from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico

class AssetsZIPHF175(unittest.TestCase):
    def test_metodos_e_bytes_preservados(self):
        arquivos = {
            "assets/img/foto.webp": (b"RIFF" + bytes(range(256)) * 5),
            "assets/img/foto.jpg": bytes(range(256)) * 4,
            "assets/img/foto.avif": b"avif" + bytes(range(128)),
            "assets/img/logo.png": b"PNG" * 200,
            "index.html": b"<html>AlphaFest</html>",
        }
        destino = io.BytesIO()
        with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for nome, dados in arquivos.items():
                escrever_asset_zip_hf175(z, nome, dados)
        with zipfile.ZipFile(io.BytesIO(destino.getvalue())) as z:
            for nome, dados in arquivos.items():
                self.assertEqual(z.read(nome), dados)
                metodo = z.getinfo(nome).compress_type
                if nome.endswith((".webp", ".jpg", ".avif")):
                    self.assertEqual(metodo, zipfile.ZIP_STORED)
                else:
                    self.assertEqual(metodo, zipfile.ZIP_DEFLATED)

    def test_pacote_com_webp_preserva_asset_publicavel(self):
        img = Image.new("RGB", (16, 16), (30, 80, 160))
        buffer = io.BytesIO()
        img.save(buffer, format="WEBP")
        conteudo = buffer.getvalue()
        uri = "data:image/webp;base64," + base64.b64encode(conteudo).decode("ascii")
        html = '<html><head><title>AlphaFest</title></head><body>' + (
            '<img src="' + uri + '" alt="Produto demonstracao">'
        ) + '</body></html>'
        pacote = gerar_pacote_producao(html, dicas_content=[])
        with zipfile.ZipFile(io.BytesIO(pacote)) as z:
            paths = [x for x in z.namelist() if x.startswith("assets/img/")]
            self.assertGreaterEqual(len(paths), 1)
            webps = [x for x in paths if x.endswith(".webp")]
            self.assertTrue(webps)
            self.assertTrue(any(z.read(x) == conteudo for x in webps))
            self.assertTrue(all(z.getinfo(x).compress_type == zipfile.ZIP_STORED for x in webps))
            self.assertIn("privacidade/index.html", z.namelist())
            self.assertIn("como-encomendar/index.html", z.namelist())
        assets, _ = extrair_pacote_publico(pacote)
        self.assertTrue(any(v == conteudo for k, v in assets.items() if k.endswith(".webp")))

    def test_png_e_html_continuam_compressao_normal(self):
        dest = io.BytesIO()
        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as z:
            escrever_asset_zip_hf175(z, "assets/img/a.png", b"abc" * 1000)
            escrever_asset_zip_hf175(z, "home/index.html", b"<html></html>" * 100)
        with zipfile.ZipFile(dest) as z:
            self.assertEqual(z.getinfo("assets/img/a.png").compress_type, zipfile.ZIP_DEFLATED)
            self.assertEqual(z.getinfo("home/index.html").compress_type, zipfile.ZIP_DEFLATED)

if __name__ == "__main__":
    unittest.main()
