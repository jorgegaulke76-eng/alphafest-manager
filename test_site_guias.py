"""Guias e ferramentas digitais: produtos Hotmart, página e pacote do site."""
from __future__ import annotations

import io
import unittest
import zipfile

from site_alphafest.site_guias_service import GRUPOS_GUIAS, PRODUTOS_GUIAS, guias_page
from site_alphafest.site_digital_service import digital_page
from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico, criar_manifesto
from site_alphafest.site_production_service import gerar_pacote_producao


class TestGuiasFerramentas(unittest.TestCase):
    def test_pagina_produtos_precos_e_links_hotmart(self):
        page = guias_page("11972949533", "")
        self.assertIn("<h1>Guias e ferramentas digitais</h1>", page)
        self.assertIn('<link rel="canonical" href="https://alphafest.com.br/guias-e-ferramentas/">', page)
        self.assertIn('"@type":"BreadcrumbList"', page)
        self.assertEqual(len(PRODUTOS_GUIAS), 7)
        for nome, _texto, preco, link in PRODUTOS_GUIAS:
            self.assertIn(nome, page)
            self.assertIn(preco, page)
            self.assertIn(link, page)
        self.assertEqual(page.count(">Comprar agora</a>"), 7)
        self.assertIn("https://go.hotmart.com/M107633976M", page)
        self.assertIn("https://go.hotmart.com/T107335383E", page)
        self.assertIn("Para quem imprime 3D e laser", page)
        self.assertIn("Para o seu negócio", page)
        self.assertIn("Compra segura pela Hotmart", page)
        self.assertEqual(page.count("<h1>"), 1)

    def test_grupos_com_dois_e_cinco_produtos(self):
        self.assertEqual([len(produtos) for _grupo, produtos in GRUPOS_GUIAS], [2, 5])

    def test_pagina_digital_liga_para_guias(self):
        page = digital_page("11972949533", "")
        self.assertIn("Guias e ferramentas", page)
        self.assertIn('href="/guias-e-ferramentas/"', page)

    def test_pacote_sitemap_manifesto(self):
        home = '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title></head><body><main><h1>AlphaFest</h1></main></body></html>'
        pack = gerar_pacote_producao(home, total_produtos=0, dicas_content=[], posts_content=[],
                                    dicas_whatsapp="11972949533", corporate_products=[])
        with zipfile.ZipFile(io.BytesIO(pack)) as zf:
            self.assertIn("guias-e-ferramentas/index.html", zf.namelist())
            sitemap = zf.read("sitemap.xml").decode("utf-8")
            self.assertIn("https://alphafest.com.br/guias-e-ferramentas/", sitemap)
        assets, _ = extrair_pacote_publico(pack)
        manifest, _ = criar_manifesto(assets)
        self.assertIn("/guias-e-ferramentas/index.html", assets)
        self.assertIn("/guias-e-ferramentas/index.html", manifest)


if __name__ == "__main__":
    unittest.main()
