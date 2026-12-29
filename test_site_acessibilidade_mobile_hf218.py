"""HF218 — busca e navegacao mobile acessiveis, sem rede e sem dados reais."""
from copy import deepcopy
from html.parser import HTMLParser
import re
import unittest

from site_alphafest.site_vitrine_service import gerar_html_vitrine


class SemanticaBusca(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs = []
        self.ids = {}
        self.label_open = False
        self.search_label = ""

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if "id" in attr:
            self.ids[attr["id"]] = attr
        if tag == "label" and "search" in attr.get("class", "").split():
            self.label_open = True
        if tag == "input" and attr.get("id") == "search":
            self.inputs.append((attr, self.label_open))

    def handle_data(self, content):
        if self.label_open:
            self.search_label += content

    def handle_endtag(self, tag):
        if tag == "label" and self.label_open:
            self.label_open = False


class VitrineMobileHF218(unittest.TestCase):
    def setUp(self):
        self.products = [
            {"Nome": "Topo de bolo Teste", "Categoria": "PAPELARIA",
             "Subcategoria": "TOPOS DE BOLO",
             "DescricaoCompleta": "Topo fictício para festa.",
             "Imagens": ["https://example.invalid/topo.png"],
             "PublicarSite": True, "Ativo": True},
            {"Nome": "Caneca Teste", "Categoria": "PERSONALIZADOS",
             "Subcategoria": "CANECAS",
             "DescricaoCompleta": "Caneca fictícia.",
             "Imagens": ["https://example.invalid/caneca.png"],
             "PublicarSite": True, "Ativo": True},
        ]
        self.company = {"nome": "AlphaFest Teste", "celular": "11999991234"}

    def page(self, *, taxonomy=False, preview=False):
        return gerar_html_vitrine(self.products, self.company,
                                  usar_taxonomia_catalogo=taxonomy,
                                  modo_preview=preview)

    def test_busca_tem_nome_acessivel_em_ambas_as_navegacoes(self):
        for taxonomy in (True, False):
            with self.subTest(taxonomy=taxonomy):
                page = self.page(taxonomy=taxonomy)
                html = SemanticaBusca()
                html.feed(page)
                self.assertEqual(len(html.inputs), 1)
                input_attrs, inside_label = html.inputs[0]
                self.assertTrue(inside_label)
                self.assertIn("Buscar produtos por nome", html.search_label)
                self.assertEqual(input_attrs["type"], "search")
                self.assertEqual(input_attrs["inputmode"], "search")
                self.assertEqual(input_attrs["enterkeyhint"], "search")
                self.assertEqual(input_attrs["aria-controls"], "grid")
                self.assertEqual(input_attrs["aria-describedby"], "result-count")
                self.assertIn("grid", html.ids)

    def test_quantidade_resultados_e_anunciada_dinamicamente(self):
        for taxonomy in (True, False):
            page = self.page(taxonomy=taxonomy)
            dom = SemanticaBusca()
            dom.feed(page)
            count = dom.ids["result-count"]
            self.assertEqual(count.get("role"), "status")
            self.assertEqual(count.get("aria-live"), "polite")
            self.assertEqual(count.get("aria-atomic"), "true")
            self.assertIn("produto(s)", page)

    def test_foco_por_teclado_visivel_no_buscar_e_orcamento(self):
        page = self.page()
        for selector in (".search input:focus-visible",
                         ".filter:focus-visible",
                         ".product-card:focus-visible",
                         ".product-detail-close:focus-visible",
                         ".cta:focus-visible",
                         ".mobile-whatsapp:focus-visible"):
            self.assertIn(selector, page)
        self.assertIn("outline:3px solid #075b9d", page)

    def test_touch_targets_filtragem_e_fechar_ficha(self):
        page = self.page(taxonomy=True)
        self.assertIn(".filter{padding:10px 13px;min-height:44px}", page)
        self.assertIn(".subfilter{padding:9px 12px;min-height:44px}", page)
        self.assertIn(".product-detail-close{position:absolute;right:10px;top:9px;z-index:40;width:44px;height:44px}", page)
        self.assertIn("aria-label=\"Fechar detalhes\"", page)

    def test_espaco_reservado_whatsapp_em_telas_com_area_segura(self):
        page = self.page()
        self.assertIn("padding-bottom:calc(76px + env(safe-area-inset-bottom))", page)
        self.assertIn("bottom:max(10px,env(safe-area-inset-bottom))", page)
        self.assertIn("#produtos{scroll-margin-top:82px}", page)

    def test_usuarios_reducao_movimento_nao_sofrem_animacao(self):
        page = self.page()
        self.assertIn("@media(prefers-reduced-motion:reduce)", page)
        self.assertIn("scroll-behavior:auto", page)

    def test_ficha_e_whatsapp_permanecem_inalterados(self):
        page = self.page(taxonomy=True)
        self.assertIn('id="product-detail-modal"', page)
        self.assertIn('id="product-detail-whatsapp"', page)
        self.assertIn('class="mobile-whatsapp"', page)
        self.assertIn("https://wa.me/", page)
        self.assertIn("Topo de bolo Teste", page)
        self.assertIn("Caneca Teste", page)

    def test_previa_e_producao_recebem_mesmo_recurso(self):
        for preview in (False, True):
            page = self.page(preview=preview)
            self.assertIn('aria-describedby="result-count"', page)
            self.assertIn('role="status" aria-live="polite"', page)
            self.assertIn('enterkeyhint="search"', page)

    def test_geracao_nao_altera_catalogo_ou_empresa(self):
        initial_products = deepcopy(self.products)
        initial_company = deepcopy(self.company)
        self.page(taxonomy=True)
        self.assertEqual(self.products, initial_products)
        self.assertEqual(self.company, initial_company)


if __name__ == "__main__":
    unittest.main()
