"""Validações isoladas da landing Criaê e integração comercial HF285."""
from __future__ import annotations

import re
import unittest
from site_criae_hf285_service import criae_page, inject_criae_home


class TestCriaeHF285(unittest.TestCase):
    def test_home_injeta_uma_vez(self):
        base = '<nav class="site-nav"><div class="site-nav-in"><a href="/empresas/">Para Empresas</a></div></nav><main class="main" id="produtos"></main>'
        result = inject_criae_home(base)
        self.assertIn('href="/criae/"', result)
        self.assertEqual(result.count('id="criae-alphafest"'), 1)
        self.assertEqual(result, inject_criae_home(result))

    def test_landing_conteudo_e_identidade(self):
        page = criae_page('11972949533', '<html></html>')
        for item in ('Criaê', '/criae/', 'canonical', 'corp-form',
                     'Silhueta pré-estampada', 'Cenário pré-estampado',
                     'Criaê Fun - 50', 'Criaê Experience - 100',
                     'Criaê - Oficinas e Experiências Personalizadas'):
            self.assertIn(item, page)
        self.assertNotIn('R$ 2.490', page)
        self.assertNotIn('href="javascript:', page)
        self.assertIn('https://wa.me/5511972949533', page)
        self.assertIn('type="application/ld+json"', page)

    def test_nao_substitui_mascote_por_inventado(self):
        page = criae_page('11972949533', '<html></html>')
        self.assertNotIn('https://images.unsplash.com', page)
        self.assertNotIn('https://placehold.co', page)


if __name__ == '__main__':
    unittest.main()
