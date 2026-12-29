"""HF273 — regressão offline da grade responsiva de categorias.

A medição em Chromium a 320, 390, 414, 620 e 768 px foi validada antes
da mudança, aplicando exatamente o CSS abaixo ao site HF272 publicado.
Sem dados reais, uploads, rede ou alteração de preços.
"""
import unittest
from copy import deepcopy

from site_alphafest.site_vitrine_service import gerar_html_vitrine
from site_alphafest.site_visual_hf48_service import aplicar_visual_hf48, _categorias_html


class TestGradeCategoriasMobileHF273(unittest.TestCase):
    def setUp(self):
        self.catalogo = [
            {"Nome": "Caneca fictícia", "Categoria": "COPOS E CANECAS",
             "Subcategoria": "CANECAS", "Ativo": True, "PublicarSite": True,
             "DescricaoCompleta": "Caneca ilustrativa para teste.",
             "Imagens": ["https://example.invalid/caneca.png"]},
            {"Nome": "Cortador fictício", "Categoria": "CARIMBOS E CORTADORES",
             "Subcategoria": "CORTADORES", "Ativo": True, "PublicarSite": True,
             "DescricaoCompleta": "Cortador ilustrativo para teste.",
             "Imagens": ["https://example.invalid/cortador.png"]},
        ]
        self.empresa = {"nome": "AlphaFest Teste", "celular": "11999991234"}

    def _gerar(self, preview):
        base = gerar_html_vitrine(
            self.catalogo, self.empresa,
            modo_preview=preview,
            usar_taxonomia_catalogo=True,
        )
        return aplicar_visual_hf48(
            base, self.catalogo, self.empresa,
            incluir_galeria=False, usar_mascotes=False,
        )

    def test_grade_usa_colunas_flexiveis_sem_minimo_intrinseco(self):
        for preview in (True, False):
            with self.subTest(preview=preview):
                pagina = self._gerar(preview)
                self.assertIn(
                    ".hf48-category-grid{grid-template-columns:"
                    "repeat(2,minmax(0,1fr));gap:9px}", pagina
                )
                self.assertIn(
                    ".hf48-category-card{min-width:0;max-width:100%;box-sizing:border-box;"
                    "padding:11px;gap:8px}", pagina
                )
                self.assertIn(".hf48-cat-icon{width:38px;height:38px;flex:0 0 38px", pagina)
                self.assertNotIn("grid-template-columns:1fr 1fr;gap:9px", pagina)

    def test_catalogo_e_controles_originais_sao_preservados(self):
        inicio = deepcopy(self.catalogo)
        pagina = self._gerar(False)
        categorias = _categorias_html(self.catalogo)
        self.assertIn('class="hf48-category-grid"', categorias)
        self.assertIn("COPOS E CANECAS", categorias)
        self.assertIn("CARIMBOS E CORTADORES", categorias)
        self.assertIn("data-hf48-cat=", categorias)
        self.assertIn("id=\"product-detail-modal\"", pagina)
        self.assertEqual(self.catalogo, inicio)


if __name__ == "__main__":
    unittest.main()
