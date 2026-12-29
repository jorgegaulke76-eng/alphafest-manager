"""HF282: a vitrine corporativa exibe somente produtos do catálogo aptos à proposta B2B."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from site_alphafest.site_corporativo_service import _galeria_produtos_corporativos, corporate_page


def item(nome, categoria, subcategoria=""):
    return {
        "nome": nome, "categoria": categoria, "subcategoria": subcategoria,
        "imagem_principal": "https://example.invalid/" + nome.lower().replace(" ", "-") + ".jpg",
    }


class GaleriaCorporativaHF282(unittest.TestCase):
    def test_categoria_3d_isolada_nao_exibe_topo_de_bolo(self):
        catalogo = [
            item("TOPO DE BOLO", "Impressão 3D", "Decoração de festa"),
            item("CANECA PERSONALIZADA", "Sublimação", "Canecas"),
            item("CHAVEIRO PERSONALIZADO EMPRESA", "Impressão 3D", "Chaveiros"),
            item("ADESIVO VINIL PARA COPO", "Gráfica", "Adesivos"),
        ]
        with patch("site_alphafest.site_vitrine_service.selecionar_produtos_vitrine", return_value=catalogo):
            html = _galeria_produtos_corporativos(catalogo)
        self.assertIn("CANECA PERSONALIZADA", html)
        self.assertIn("CHAVEIRO PERSONALIZADO EMPRESA", html)
        self.assertIn("ADESIVO VINIL PARA COPO", html)
        self.assertNotIn("TOPO DE BOLO", html)
        self.assertEqual(html.count('class="corp-prod"'), 3)

    def test_prefere_chaveiro_corporativo_a_tema_infantil(self):
        catalogo = [
            item("CHAVEIRO SAFARI", "Impressão 3D", "Chaveiros"),
            item("CHAVEIRO PERSONALIZADO EMPRESA", "Impressão 3D", "Chaveiros"),
        ]
        with patch("site_alphafest.site_vitrine_service.selecionar_produtos_vitrine", return_value=catalogo):
            html = _galeria_produtos_corporativos(catalogo)
        self.assertIn("CHAVEIRO PERSONALIZADO EMPRESA", html)
        self.assertNotIn("CHAVEIRO SAFARI", html)
        self.assertEqual(html.count('class="corp-prod"'), 1)

    def test_sem_produto_corporativo_nao_inventa_imagens(self):
        catalogo = [item("TOPO DE BOLO", "Impressão 3D", "Decoração de festa")]
        with patch("site_alphafest.site_vitrine_service.selecionar_produtos_vitrine", return_value=catalogo):
            html = _galeria_produtos_corporativos(catalogo)
        self.assertEqual(html, "")

    def test_metadados_orcamento_e_home_preservados(self):
        html = corporate_page({"whatsapp_catalogo": "11972949533"}, produtos=[])
        self.assertIn("<h1>Brindes personalizados para empresas em Itatiba</h1>", html)
        self.assertIn('<link rel="canonical" href="https://alphafest.com.br/empresas/">', html)
        self.assertIn('<form id="corp-form">', html)
        self.assertIn("Solicitar pelo WhatsApp", html)
        self.assertIn('"pagina": "empresas"', html)


if __name__ == "__main__":
    unittest.main()
