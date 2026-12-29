"""HF283: flagship pages, approved product photos, quote form and Cloudflare ZIP."""
from __future__ import annotations

import io
import re
import unittest
import zipfile
from unittest.mock import patch

from site_alphafest.site_especialidades_hf283_service import (
    ESPECIALIDADES_HF283, especialidade_page, _galeria_especialidade_hf283,
)
from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico, criar_manifesto
from site_alphafest.site_production_service import gerar_pacote_producao
from site_alphafest.site_completo_service import _bloco_servicos


class TestEspecialidadesHF283(unittest.TestCase):
    def test_paginas_distintas_seo_formulario_sem_precos_inventados(self):
        for slug, info in ESPECIALIDADES_HF283.items():
            with self.subTest(slug=slug):
                page = especialidade_page(slug, "11972949533", "")
                self.assertIn("<h1>" + info["h1"] + "</h1>", page)
                self.assertIn('<link rel="canonical" href="https://alphafest.com.br/' + slug + '/">', page)
                self.assertIn('<meta name="robots" content="index,follow">', page)
                self.assertIn('<meta property="og:title"', page)
                self.assertIn('"@type":"BreadcrumbList"', page)
                self.assertIn('<form class="afsp-form" id="corp-form">', page)
                self.assertIn("Solicitar pelo WhatsApp", page)
                self.assertIn('"pagina": "' + slug + '"', page)
                self.assertEqual(page.count("<h1>"), 1)
                self.assertEqual(page.count('name="description"'), 1)
                description = re.search(r'name="description" content="([^"]+)"', page).group(1)
                self.assertTrue(80 <= len(description) <= 160, (slug, len(description)))
                self.assertNotIn("R$ ", page)

    def test_galeria_foto_real_filtrada_por_assunto(self):
        aprovados = [
            {"nome":"TOPO DE BOLO MARIA", "categoria":"PAPELARIA", "subcategoria":"TOPOS DE BOLO", "imagem_principal":"https://example.invalid/topo.jpg"},
            {"nome":"PAPEL DE ARROZ PERSONALIZADO", "categoria":"PAPEL DE ARROZ", "imagem_principal":"https://example.invalid/arroz.jpg"},
            {"nome":"CHAVEIRO 3D", "categoria":"IMPRESSÃO 3D", "imagem_principal":"https://example.invalid/chaveiro.jpg"},
            {"nome":"CONVITE DIGITAL ANIVERSARIO", "categoria":"CONVITE", "imagem_principal":"https://example.invalid/convite.jpg"},
            {"nome":"GRAVACAO LASER COPO TERMICO", "categoria":"GRAVACAO LASER", "imagem_principal":"https://example.invalid/laser.jpg"},
            {"nome":"TOPO DE BOLO SEM FOTO", "categoria":"PAPELARIA", "imagem_principal":""},
        ]
        with patch("site_alphafest.site_especialidades_hf283_service.selecionar_produtos_vitrine", return_value=aprovados):
            for slug, produto, excluidos in (
                ("topos-de-bolo", "TOPO DE BOLO MARIA", ("PAPEL DE ARROZ PERSONALIZADO", "CHAVEIRO 3D")),
                ("papel-de-arroz", "PAPEL DE ARROZ PERSONALIZADO", ("TOPO DE BOLO MARIA", "CHAVEIRO 3D")),
                ("impressao-3d", "CHAVEIRO 3D", ("TOPO DE BOLO MARIA", "PAPEL DE ARROZ PERSONALIZADO")),
                ("convites-papelaria", "CONVITE DIGITAL ANIVERSARIO", ("TOPO DE BOLO MARIA", "CHAVEIRO 3D")),
                ("gravacao-laser", "GRAVACAO LASER COPO TERMICO", ("TOPO DE BOLO MARIA", "CONVITE DIGITAL ANIVERSARIO")),
            ):
                with self.subTest(slug=slug):
                    html = _galeria_especialidade_hf283(slug, [{"dummy":True}])
                    self.assertIn(produto, html)
                    for other in excluidos:
                        self.assertNotIn(other, html)
                    self.assertEqual(html.count('class="afsp-produto"'), 1)

    def test_sem_produtos_reais_nao_inventa_galeria(self):
        with patch("site_alphafest.site_especialidades_hf283_service.selecionar_produtos_vitrine", return_value=[]):
            html = especialidade_page("papel-de-arroz", "", "", produtos=[])
        self.assertNotIn('class="afsp-galeria"', html)
        self.assertIn("<form", html)

    def test_home_destaca_tres_carros_chefe_com_links_reais(self):
        html = _bloco_servicos(guia_kit_publicado=True)
        for slug in ESPECIALIDADES_HF283:
            self.assertIn('href="/' + slug + '/"', html)
        self.assertEqual(html.count('class="service-featured-label"'), 3)

    def test_zip_sitemap_e_manifesto_cloudflare_incluem_todas_as_paginas(self):
        home = '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title></head><body><main><h1>AlphaFest</h1></main></body></html>'
        pack = gerar_pacote_producao(home, total_produtos=0, dicas_content=[], posts_content=[],
                                    dicas_whatsapp="11972949533", corporate_products=[])
        with zipfile.ZipFile(io.BytesIO(pack)) as zf:
            sitemap = zf.read("sitemap.xml").decode("utf-8")
            for slug in ESPECIALIDADES_HF283:
                self.assertIn(slug + "/index.html", zf.namelist())
                self.assertIn("https://alphafest.com.br/" + slug + "/", sitemap)
        assets, _ = extrair_pacote_publico(pack)
        manifest, _ = criar_manifesto(assets)
        for slug in ESPECIALIDADES_HF283:
            route = "/" + slug + "/index.html"
            self.assertIn(route, assets)
            self.assertIn(route, manifest)


if __name__ == "__main__":
    unittest.main()
