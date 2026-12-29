"""HF280 - prévia comercial isolada, sem rede nem deploy."""
import unittest
from unittest.mock import patch

from site_alphafest.site_preview_hf280_service import gerar_preview_grafica_hf280, gerar_preview_especialidade_hf283


class TestPreviewGraficaHF280(unittest.TestCase):
    def setUp(self):
        self.shell = (
            '<!doctype html><html><head><style>.header{color:#075a9c}</style></head>'
            '<body><header class="header">Marca AlphaFest</header>'
            '<nav class="site-nav">Serviços</nav>'
            '<footer class="footer">Rodapé da Home</footer></body></html>'
        )

    def test_preview_da_pagina_sem_publicar(self):
        anterior = self.shell
        pagina = gerar_preview_grafica_hf280(
            self.shell, [], {"whatsapp_catalogo": "11972949533"},
        )
        self.assertEqual(self.shell, anterior)
        self.assertIn("PRÉVIA INTERNA · GRÁFICA RÁPIDA · NÃO PUBLICADA", pagina)
        self.assertIn("<title>Gráfica rápida em Itatiba | AlphaFest</title>", pagina)
        self.assertIn("https://wa.me/5511972949533?text=", pagina)
        self.assertIn("Marca AlphaFest", pagina)
        self.assertIn('class="site-nav"', pagina)
        self.assertEqual(pagina.count("<h1>"), 1)
        self.assertNotIn("R$ ", pagina)

    def test_galeria_usa_cadastrados_e_resolvedor(self):
        produtos = [{"nome": "ADESIVO 4CM", "categoria": "GRÁFICA",
                     "imagem_principal": "https://example.invalid/adesivo.jpg"}]
        with patch("site_alphafest.site_grafica_hf278_service.selecionar_produtos_vitrine", return_value=produtos):
            pagina = gerar_preview_grafica_hf280(
                self.shell, produtos, {"celular": "11972949533"},
                imagem_resolver=lambda src: src,
            )
        self.assertIn("ADESIVO 4CM", pagina)
        self.assertIn('href="/?produto=adesivo-4cm"', pagina)

    def test_as_tres_especialidades_possuem_preview_antes_de_publicar(self):
        for slug, nome in (
            ("topos-de-bolo", "TOPOS DE BOLO"),
            ("papel-de-arroz", "PAPEL DE ARROZ"),
            ("impressao-3d", "IMPRESSÃO 3D"),
        ):
            with self.subTest(slug=slug):
                pagina = gerar_preview_especialidade_hf283(
                    self.shell, [], {"whatsapp_catalogo": "11972949533"}, slug
                )
                self.assertIn("PRÉVIA INTERNA · " + nome + " · NÃO PUBLICADA", pagina)
                self.assertIn("Marca AlphaFest", pagina)
                self.assertIn('href="https://alphafest.com.br/' + slug + '/"', pagina)
                self.assertIn('id="corp-form"', pagina)

    def test_nao_gera_preview_sem_home(self):
        self.assertEqual(gerar_preview_grafica_hf280("", [], {}), "")


if __name__ == "__main__":
    unittest.main()
