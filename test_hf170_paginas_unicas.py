"""HF170 — garantir geração única de páginas no ZIP, sem rede nem clientes."""
import io
import unittest
import zipfile
from unittest.mock import patch
from xml.etree import ElementTree

from site_alphafest.site_production_service import gerar_pacote_producao


HTML = '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title></head><body><h1>Teste</h1></body></html>'


class PaginasHF170(unittest.TestCase):
    def test_geradores_executados_apenas_uma_vez(self):
        with (
            patch("site_alphafest.site_production_service.paginas_dicas",
                  return_value={"dicas/exemplo/index.html": HTML}) as dicas,
            patch("site_alphafest.site_production_service.paginas_institucionais",
                  return_value={"privacidade/index.html": HTML,
                                "como-encomendar/index.html": HTML}) as institucionais,
            patch("site_alphafest.site_production_service.archive_pages",
                  return_value={"novidades/index.html": HTML}) as novidades,
            patch("site_alphafest.site_production_service.corporate_page",
                  return_value=HTML) as empresas,
        ):
            pacote = gerar_pacote_producao(HTML)
            dicas.assert_called_once()
            institucionais.assert_called_once()
            novidades.assert_called_once()
            empresas.assert_called_once()
        with zipfile.ZipFile(io.BytesIO(pacote)) as z:
            nomes = z.namelist()
            for caminho in ("dicas/exemplo/index.html", "privacidade/index.html",
                            "como-encomendar/index.html", "novidades/index.html",
                            "empresas/index.html"):
                self.assertEqual(nomes.count(caminho), 1)
                self.assertIn("Teste", z.read(caminho).decode("utf-8"))
            xml = ElementTree.fromstring(z.read("sitemap.xml"))
            urls = [el.text for el in xml.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/"
                                                  "{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            for rota in ("dicas/exemplo/", "privacidade/", "como-encomendar/",
                         "novidades/", "empresas/"):
                self.assertEqual(urls.count("https://alphafest.com.br/" + rota), 1)

    def test_nao_duplica_gerador_mesmo_com_conteudo_diferente_por_chamada(self):
        def unico(*args, **kwargs):
            unico.chamadas += 1
            if unico.chamadas > 1:
                raise AssertionError("Geração de dicas repetida")
            return {"dicas/unica/index.html": HTML}
        unico.chamadas = 0
        with patch("site_alphafest.site_production_service.paginas_dicas", side_effect=unico):
            pacote = gerar_pacote_producao(HTML)
        self.assertEqual(unico.chamadas, 1)
        with zipfile.ZipFile(io.BytesIO(pacote)) as z:
            self.assertIn("dicas/unica/index.html", z.namelist())


if __name__ == "__main__":
    unittest.main()
