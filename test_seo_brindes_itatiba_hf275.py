"""HF275: busca local de brindes sem impacto na jornada de orcamento."""
import re
import unittest

from site_corporativo_service import corporate_page, inject_corporate_home


class SEOBrindesItatibaHF275(unittest.TestCase):
    def test_home_tem_contexto_local_e_link_corporativo_sem_duplicar(self):
        inicio = '<html><head></head><body><main class="main" id="produtos">Catalogo AlphaFest</main></body></html>'
        saida = inject_corporate_home(inicio)
        self.assertIn('<h2>Brindes personalizados para empresas em Itatiba</h2>', saida)
        self.assertIn('<a href="/empresas/">Ver brindes e solicitar orçamento</a>', saida)
        self.assertIn("Catalogo AlphaFest", saida)
        self.assertEqual(saida.count('id="corporativo-alphafest"'), 1)
        self.assertEqual(inject_corporate_home(saida), saida)

    def test_pagina_empresa_ajuda_busca_sem_alterar_formulario(self):
        pagina = corporate_page(
            {"whatsapp_catalogo": "11972949533"},
            produtos=[],
            logo_src="https://example.invalid/logo.png",
        )
        self.assertIn('<h1>Brindes personalizados para empresas em Itatiba</h1>', pagina)
        self.assertIn('<title>Brindes corporativos em Itatiba | AlphaFest</title>', pagina)
        self.assertIn('<link rel="canonical" href="https://alphafest.com.br/empresas/">', pagina)
        self.assertIn('href="/dicas/brindes-personalizados-para-empresas-como-escolher-sem-desperdicar/"', pagina)
        self.assertIn('<form id="corp-form">', pagina)
        self.assertIn('<select id="corp-item" required>', pagina)
        self.assertIn('Repetir pedido anterior / reposição', pagina)
        self.assertIn('<input id="corp-qtd" type="number"', pagina)
        self.assertIn('Solicitar pelo WhatsApp', pagina)
        self.assertIn('Nenhum dado é armazenado neste formulário.', pagina)
        self.assertIn('id="af-corporate-seo"', pagina)
        self.assertEqual(pagina.count('<h1>'), 1)
        self.assertEqual(pagina.count('<link rel="canonical"'), 1)
        self.assertEqual(pagina.count('<meta name="description"'), 1)

    def test_guia_corporativo_nao_muda_destino_de_orcamento(self):
        pagina = corporate_page({"celular": "11972949533"}, produtos=[],
                                logo_src="https://example.invalid/logo.png")
        self.assertIn('href="/#produtos"', pagina)
        self.assertIn('href="#corp-form"', pagina)
        self.assertIn('href="https://alphafest.com.br/empresas/"', pagina)
        # O mesmo script de envio manual segue ativo; nao cria nova integracao.
        self.assertIn("https://wa.me/", pagina)


if __name__ == "__main__":
    unittest.main()
