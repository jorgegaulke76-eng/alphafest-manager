"""HF276 - links internos da grade de servicos, sem rede nem dados reais."""
from __future__ import annotations

from html.parser import HTMLParser
import inspect
import re
import unittest

from site_alphafest.site_completo_service import (
    SERVICOS_PADRAO,
    _ATALHOS_SERVICOS_HF276,
    _bloco_servicos,
    gerar_html_site_completo,
)


class _ServiceCardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article" and "service-card" in attrs.get("class", "").split():
            self.current = {"hrefs": [], "label": "", "title": ""}
        elif self.current is not None and tag == "a":
            self.current["hrefs"].append(attrs.get("href", ""))
        elif self.current is not None and tag == "h3":
            self.current["in_title"] = True

    def handle_data(self, data):
        if self.current is not None and self.current.get("in_title"):
            self.current["title"] += data.strip()

    def handle_endtag(self, tag):
        if self.current is None:
            return
        if tag == "h3":
            self.current.pop("in_title", None)
        if tag == "article":
            self.cards.append(self.current)
            self.current = None


class TestLinksServicosHF276(unittest.TestCase):
    def _cards(self, published):
        html = _bloco_servicos(guia_kit_publicado=published)
        p = _ServiceCardParser()
        p.feed(html)
        return p.cards, html

    def test_home_servicos_paginados_quando_guia_publicado(self):
        cards, html = self._cards(True)
        self.assertEqual(len(cards), len(SERVICOS_PADRAO))
        self.assertEqual(len(cards), 11)
        self.assertEqual(
            {link for c in cards for link in c["hrefs"]},
            {
                "/baloes-personalizados/",
                "/empresas/",
                "/grafica-rapida/",
                "/topos-de-bolo/",
                "/papel-de-arroz/",
                "/impressao-3d/",
                "/convites-papelaria/",
                "/gravacao-laser/",
                "/alphafest-digital/",
                "/?servico=personalizados#produtos",
                "/dicas/como-escolher-e-montar-um-kit-festa-personalizado/",
            },
        )
        self.assertEqual(sum(len(c["hrefs"]) for c in cards), 11)
        self.assertIn('data-af-service="personalizados"', html)
        self.assertIn('class="service-action"', html)
        self.assertIn('Conhecer balões personalizados', html)
        self.assertIn('Ver brindes para empresas', html)
        self.assertIn('Ver gráfica rápida em Itatiba', html)
        self.assertIn('Como escolher seu kit festa', html)

    def test_guia_kit_nao_publicado_nao_cria_link_quebrado(self):
        cards, html = self._cards(False)
        hrefs = [link for c in cards for link in c["hrefs"]]
        self.assertEqual(len(hrefs), 10)
        self.assertNotIn(
            "/dicas/como-escolher-e-montar-um-kit-festa-personalizado/",
            hrefs,
        )
        self.assertEqual(sum(len(c["hrefs"]) for c in cards), 10)
        self.assertEqual(len(cards), len(SERVICOS_PADRAO))
        self.assertIn('Kits &amp; composição de festa', html)
        self.assertEqual({k for k in _ATALHOS_SERVICOS_HF276}, {
            "baloes_decoracao.webp", "brindes_personalizados.webp", "kits_festa.webp", "grafica_rapida.webp",
            "category:personalizados.webp", "category:papel_arroz.webp", "impressao_3d.webp",
            "convites_papelaria.webp", "gravacao_laser.webp", "personalizados_festas.webp"
        })

    def test_estudio_3d_visivel_uma_vez_na_navegacao(self):
        empresa = {"nome": "AlphaFest", "cidade": "Itatiba", "uf": "SP"}
        for incluir_galeria in (False, True):
            with self.subTest(incluir_galeria=incluir_galeria):
                pagina = gerar_html_site_completo(
                    [], empresa, modo_preview=False,
                    incluir_galeria=incluir_galeria,
                )
                nav = re.search(r'<nav class="site-nav"[^>]*>.*?</nav>', pagina, re.S)
                self.assertIsNotNone(nav)
                self.assertEqual(nav.group(0).count('href="/estudio-3d/"'), 1)
                self.assertIn('>Estúdio 3D</a>', nav.group(0))

    def test_gerador_usa_versao_publicada_e_mantem_css_acessivel(self):
        fonte = inspect.getsource(gerar_html_site_completo)
        self.assertIn('guia_kit_publicado = any(', fonte)
        self.assertIn('for p in dicas_publicadas(dicas_lista)', fonte)
        self.assertIn('_bloco_servicos(guia_kit_publicado=guia_kit_publicado)', fonte)
        self.assertIn('inserir_chamada_dicas(pagina, dicas_lista,', fonte)
        self.assertIn('.service-card .service-action:focus-visible', fonte)
        self.assertIn('text-underline-offset:3px', fonte)


if __name__ == "__main__":
    unittest.main()
