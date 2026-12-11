"""HF287 — história do Criaê e preparação para futura marca independente."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from site_criae_brand_service import CRIAE_BRAND, HISTORIA, criae_historia_html
from site_criae_hf285_service import criae_page, _imagem_oficial
from site_criae_3d_icons import icone_3d


class CriaeStoryHF287(unittest.TestCase):
    def setUp(self):
        self.page = criae_page("11972949533", "<html></html>")

    def test_historinha_preservada_em_modulo_independente(self):
        self.assertEqual(CRIAE_BRAND.url_atual, "https://alphafest.com.br/criae/")
        self.assertEqual(CRIAE_BRAND.assinatura, "Uma Experiência AlphaFest")
        self.assertEqual(CRIAE_BRAND.slogan, "Você imagina. Você cria. Você leva!")
        for texto in (HISTORIA["titulo"], HISTORIA["pergunta"], HISTORIA["frase"]):
            self.assertIn(texto, self.page)
        self.assertIn('id="historia"', self.page)
        self.assertIn('href="#historia"', self.page)
        self.assertLess(self.page.index('id="historia"'), self.page.index('id="modalidades"'))
        self.assertEqual(self.page.count('id="historia"'), 1)
        self.assertIn('href="#orcamento"', self.page)
        self.assertIn('id="corp-form"', self.page)

    def test_mascotes_ficam_exatamente_os_originais(self):
        mascote = _imagem_oficial("assets/mascotes/thu_fox_hero.webp")
        self.assertTrue(mascote.startswith("data:image/webp;base64,"))
        self.assertEqual(self.page.count(mascote), 2)
        self.assertIn('aria-label="Mascotes oficiais Thu e Fox da AlphaFest"', self.page)
        self.assertIn("ac-story-mascots", self.page)
        self.assertIn("transform:rotate(-2deg)", self.page)
        self.assertNotIn("scaleX(-1)", self.page)

    def test_svg_ids_exclusivos_ao_repetir_icons_3d(self):
        self.assertEqual(self.page.count('class="ac-3d-icon"'), 10)
        ids = re.findall(r'<(?:linearGradient|filter) id="([^"]+)"', self.page)
        self.assertEqual(len(ids), len(set(ids)), "Gradientes SVG devem ter IDs distintos")
        self.assertIn('ac3d-livre-historia-livre-silver', self.page)
        self.assertIn('ac3d-monte-historia-monte-silver', self.page)
        with self.assertRaises(ValueError):
            icone_3d("leve", instancia='x" onload="x')

    def test_layout_alinhado_ao_site_e_adaptado_ao_mobile(self):
        for item in (
            ".ac .ac-story-layout", ".ac .ac-story-cards",
            "background:#f6fbff", "border:1px solid #dceaf7",
            "@media(max-width:780px)", "grid-template-columns:1fr",
        ):
            self.assertIn(item, self.page)
        self.assertNotIn("linear-gradient(118deg,#0658ad,#03acd9)", self.page)

    def test_sem_link_para_dominio_independente_antes_da_migracao(self):
        self.assertIn('href="https://alphafest.com.br/criae/"', self.page)
        self.assertIn('url":"https://alphafest.com.br/criae/"', self.page)
        self.assertNotIn("__HISTORIA__", self.page)
        self.assertNotIn("__CRIAE_CANONICAL__", self.page)
        self.assertNotIn("criae.com.br", self.page)
        self.assertNotIn("criae.com", self.page)

    def test_cena_nao_redesenha_logo_ou_mascotes(self):
        original = Path(__file__).resolve().parent / "assets/mascotes/thu_fox_hero.webp"
        self.assertTrue(original.is_file())
        html = criae_historia_html('<img class="ac-mascote" src="imagem-oficial">')
        self.assertIn('src="imagem-oficial"', html)
        self.assertIn("Imagine", html)
        self.assertIn("Crie", html)
        self.assertIn("Leve", html)
        self.assertNotIn("data:image/png", html)


if __name__ == "__main__":
    unittest.main()
