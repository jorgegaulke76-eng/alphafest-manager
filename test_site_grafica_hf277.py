"""HF277 - testes isolados para a pagina de grafica sem banco ou rede."""
from __future__ import annotations

import re
import unittest
from unittest.mock import patch

from site_grafica_hf277_service import grafica_page, _galeria_grafica_hf277, URL_GRAFICA_HF277
from site_production_service import gerar_pacote_producao


class TestGraficaRapidaHF277(unittest.TestCase):
    def test_seo_e_orcamento_sem_preco_nem_compra_automatica(self):
        html = grafica_page("11972949533", "")
        self.assertIn("<title>Gráfica rápida em Itatiba | AlphaFest</title>", html)
        self.assertIn('<link rel="canonical" href="' + URL_GRAFICA_HF277 + '">', html)
        self.assertIn('<meta name="robots" content="index,follow">', html)
        self.assertEqual(html.count("<h1>"), 1)
        self.assertIn("<h1>Gráfica rápida e impressos personalizados em Itatiba</h1>", html)
        self.assertIn("Adesivos, rótulos e etiquetas", html)
        self.assertIn("Cartões, folders e impressos", html)
        self.assertIn("Tags e papelaria personalizada", html)
        self.assertIn("https://wa.me/5511972949533?text=", html)
        self.assertIn("conferir e editar a mensagem", html)
        self.assertIn('type="application/ld+json"', html)
        self.assertNotIn("<form", html)
        self.assertNotIn("R$ ", html)
        self.assertEqual(html.count('<meta name="description"'), 1)
        self.assertTrue(70 <= len(re.search('name="description" content="([^"]+)"', html).group(1)) <= 160)

    def test_sem_whatsapp_exibe_contato_do_site_e_nao_inventa_numero(self):
        html = grafica_page("", "")
        self.assertIn('href="/#contato"', html)
        self.assertNotIn("https://wa.me/?text=", html)

    def test_galeria_filtra_somente_itens_aprovados_com_foto_real(self):
        mock_items = [
            {"nome": "ADESIVO 4CM", "categoria": "GRÁFICA",
             "imagem_principal": "https://example.invalid/adesivo.png"},
            {"nome": "Topo de Bolo", "categoria": "PERSONALIZADOS",
             "imagem_principal": "https://example.invalid/topo.png"},
            {"nome": "<script>teste</script>", "categoria": "GRÁFICA",
             "imagem_principal": "https://example.invalid/arte.png"},
            {"nome": "SEM FOTO", "categoria": "GRÁFICA",
             "imagem_principal": ""},
        ]
        with patch("site_grafica_hf277_service.selecionar_produtos_vitrine", return_value=mock_items):
            html = _galeria_grafica_hf277([{"ignorado": True}])
        self.assertIn("ADESIVO 4CM", html)
        self.assertIn('href="/?produto=adesivo-4cm"', html)
        self.assertNotIn("Topo de Bolo", html)
        self.assertNotIn("<script>teste</script>", html)
        self.assertIn("&lt;script&gt;teste&lt;/script&gt;", html)
        self.assertNotIn("SEM FOTO", html)
        self.assertEqual(html.count('class="afg-produto"'), 2)

    def test_pacote_producao_contem_arquivo_e_sitemap_novos(self):
        # Snapshot ficticio, sem dados operacionais ou publicacao.
        base = ('<!doctype html><html lang="pt-BR"><head><title>AlphaFest Teste</title>'
                '</head><body><main><h1>AlphaFest Teste</h1></main>'
                '<footer class="footer">Ficticio</footer></body></html>')
        import io, zipfile
        pacote = gerar_pacote_producao(base, total_produtos=0,
                   dicas_content=[], posts_content=[], dicas_whatsapp="11972949533",
                   corporate_products=[])
        with zipfile.ZipFile(io.BytesIO(pacote), "r") as z:
            nomes = z.namelist()
            self.assertIn("grafica-rapida/index.html", nomes)
            pagina = z.read("grafica-rapida/index.html").decode("utf-8")
            self.assertIn("<h1>Gráfica rápida e impressos personalizados em Itatiba</h1>", pagina)
            sitemap = z.read("sitemap.xml").decode("utf-8")
            self.assertIn(URL_GRAFICA_HF277, sitemap)


if __name__ == "__main__":
    unittest.main()
