"""AlphaFest Digital: página, pacotes aprovados, condições e pacote do site."""
from __future__ import annotations

import io
import unittest
import zipfile

from site_alphafest.site_digital_service import PLANOS_DIGITAL, digital_page
from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico, criar_manifesto
from site_alphafest.site_production_service import gerar_pacote_producao
from site_alphafest.site_completo_service import _bloco_servicos


class TestAlphaFestDigital(unittest.TestCase):
    def test_pagina_pacotes_e_cta_whatsapp(self):
        page = digital_page("11972949533", "")
        self.assertIn("<h1>AlphaFest Digital — seu negócio no digital</h1>", page)
        self.assertIn('<link rel="canonical" href="https://alphafest.com.br/alphafest-digital/">', page)
        self.assertIn('"@type":"BreadcrumbList"', page)
        for _nome, preco, _periodo, _nota in PLANOS_DIGITAL:
            self.assertIn(preco, page)
        self.assertIn("R$ 14,90", page)
        self.assertIn("R$ 39,90", page)
        self.assertIn("R$ 399,00", page)
        self.assertIn("Mercado Pago", page)
        self.assertIn("https://wa.me/5511972949533?text=", page)
        self.assertIn("vitrine de vendas", page.lower())
        self.assertIn("precificação", page)
        self.assertEqual(page.count("<h1>"), 1)

    def test_condicoes_dominio_registro_br(self):
        page = digital_page("11972949533", "")
        self.assertIn("Condições", page)
        self.assertIn('href="https://registro.br/"', page)
        self.assertIn("pago por ele diretamente", page)
        self.assertIn("3 dias úteis", page)
        self.assertIn("5 dias úteis", page)
        self.assertIn("7 dias corridos", page)
        self.assertIn("hospedagem está inclusa", page)

    def test_home_card_e_pacote_sitemap_manifesto(self):
        html = _bloco_servicos(guia_kit_publicado=True)
        self.assertIn('href="/alphafest-digital/"', html)
        self.assertIn("AlphaFest Digital", html)
        home = '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title></head><body><main><h1>AlphaFest</h1></main></body></html>'
        pack = gerar_pacote_producao(home, total_produtos=0, dicas_content=[], posts_content=[],
                                    dicas_whatsapp="11972949533", corporate_products=[])
        with zipfile.ZipFile(io.BytesIO(pack)) as zf:
            self.assertIn("alphafest-digital/index.html", zf.namelist())
            sitemap = zf.read("sitemap.xml").decode("utf-8")
            self.assertIn("https://alphafest.com.br/alphafest-digital/", sitemap)
        assets, _ = extrair_pacote_publico(pack)
        manifest, _ = criar_manifesto(assets)
        self.assertIn("/alphafest-digital/index.html", assets)
        self.assertIn("/alphafest-digital/index.html", manifest)


if __name__ == "__main__":
    unittest.main()
