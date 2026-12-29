"""Validações isoladas da landing Criaê e integração comercial HF285."""
from __future__ import annotations

import re
import io
import zipfile
import base64
import unittest
from pathlib import Path
from PIL import Image
from site_alphafest.site_criae_hf285_service import criae_page, inject_criae_home
from site_alphafest.site_production_service import gerar_pacote_producao
from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico, criar_manifesto
from site_alphafest.site_quote_forms import quote_form_script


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
                     'CRIAÊ Fun - 50 participantes', 'CRIAÊ Experience - 100 participantes',
                     'CRIAÊ Oficinas Personalizadas em Itatiba | AlphaFest'):
            self.assertIn(item, page)
        self.assertNotIn('R$ 2.490', page)
        self.assertNotIn('href="javascript:', page)
        self.assertIn('https://wa.me/5511972949533', page)
        self.assertIn('type="application/ld+json"', page)

    def test_logo_original_criae_incorporado_com_transparencia(self):
        logo_path = Path(__file__).resolve().parent / 'assets' / 'criae' / 'criae_logo_oficial.webp'
        self.assertTrue(logo_path.is_file(), 'Logotipo original Criae ausente')
        with Image.open(logo_path) as logo:
            self.assertEqual(logo.format, 'WEBP')
            self.assertGreaterEqual(logo.size[0], 600)
            self.assertEqual(logo.size[0], logo.size[1])
            self.assertEqual(logo.convert('RGBA').getpixel((0, 0))[3], 0)
        page = criae_page('11972949533', '<html></html>')
        match = re.search(r'class="ac-logo" src="data:image/webp;base64,([^"]+)"', page)
        self.assertIsNotNone(match, 'A pagina precisa exibir a arte original, nao um titulo alternativo')
        self.assertEqual(base64.b64decode(match.group(1)), logo_path.read_bytes())

    def test_pagina_herda_css_cabecalho_menu_e_rodape_da_home(self):
        shell = ('<html><head><style>.header{background:#0796e8}</style></head><body>'
                 '<header class="header"><img alt="Logo oficial AlphaFest"></header>'
                 '<nav class="site-nav"><div class="site-nav-in"><a href="#produtos">Produtos</a></div></nav>'
                 '<footer class="footer">Rodapé oficial</footer></body></html>')
        page = criae_page('11972949533', shell)
        self.assertIn('.header{background:#0796e8}', page)
        self.assertIn('<header class="header">', page)
        self.assertIn('alt="Logo oficial AlphaFest"', page)
        self.assertIn('href="/#produtos"', page)
        self.assertIn('<footer class="footer">Rodapé oficial</footer>', page)
        self.assertIn('max-width:1100px', page)

    def test_componentes_seguem_especialidades_alfafest(self):
        page = criae_page('11972949533', '<html></html>')
        self.assertIn('<h1>CRIAÊ Oficinas Personalizadas</h1>', page)
        self.assertIn('background:#f6fbff', page)
        self.assertIn('color:#075a9c', page)
        self.assertIn('Criaê Experience', page)
        self.assertIn('100 participantes', page)
        self.assertNotIn('linear-gradient(118deg,#0658ad,#03acd9)', page)
        for emoji in ('✏️', '🖼️', '🏡', '🐶', '🌸'):
            self.assertNotIn(emoji, page)

    def test_icones_3d_sem_cdn_e_sem_alterar_logos(self):
        from site_alphafest.site_criae_3d_icons import icone_3d
        from site_alphafest.site_criae_3d_icons import _ICONS
        expected = {"livre", "contorno", "cenario", "escolha", "monte", "personalize", "leve",
                    "bone", "necessaire", "caneca-porcelana", "caneca-polimero", "chaveiro", "blocos-3d", "cordao"}
        self.assertEqual(set(_ICONS), expected)
        page = criae_page('11972949533', '<html></html>')
        self.assertEqual(page.count('class="ac-3d-icon"'), 22)
        self.assertEqual(page.count('aria-hidden="true" focusable="false"'), 22)
        for icon in sorted(expected):
            self.assertIn('ac3d-' + icon, page)
            self.assertIn('<svg', icone_3d(icon))
        self.assertNotIn('__ICON_', page)
        self.assertNotIn('https://fonts.googleapis.com', page)
        self.assertNotIn('images.unsplash.com', page)
        self.assertIn('alt="Logotipo oficial Criaê', page)

    def test_origem_criae_reconhecida_sem_perder_compatibilidade(self):
        from site_alphafest.site_quote_origin import PILOTOS, ler_origem
        from pathlib import Path
        self.assertEqual(PILOTOS['criae'], ('Criaê', 'af-criae'))
        marcador = 'Código do site: AF-A1B2C3D4E5F60708 | criae | direto | af-criae'
        self.assertEqual(ler_origem(marcador)['pagina'], 'criae')
        errado = marcador.replace('af-criae', 'af-baloes')
        self.assertEqual(ler_origem(errado), {})
        edge = (Path(__file__).resolve().parent / 'supabase/functions/solicitacao-site/index.ts').read_text()
        self.assertIn('["criae", "af-criae"]', edge)

    def test_criae_no_zip_sitemap_e_manifesto(self):
        home = '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title></head><body><main><h1>AlphaFest</h1></main></body></html>'
        pack = gerar_pacote_producao(home, total_produtos=0, dicas_content=[],
                                    posts_content=[], dicas_whatsapp='11972949533',
                                    corporate_products=[])
        with zipfile.ZipFile(io.BytesIO(pack)) as zf:
            self.assertIn('criae/index.html', zf.namelist())
            self.assertIn('https://alphafest.com.br/criae/',
                          zf.read('sitemap.xml').decode('utf-8'))
            page = zf.read('criae/index.html').decode('utf-8')
            self.assertIn('class="ac-hero"', page)
            self.assertIn('name="description"', page)
            self.assertIn('CRIAÊ Experience - 100 participantes', page)
        assets, _ = extrair_pacote_publico(pack)
        manifest, _ = criar_manifesto(assets)
        self.assertIn('/criae/index.html', assets)
        self.assertIn('/criae/index.html', manifest)

    def test_script_orcamento_preserva_dados_evento(self):
        script = quote_form_script('5511972949533', 'criae')
        self.assertIn('Criaê - Oficina em eventos', script)
        for campo in ('criae-evento', 'criae-peca', 'criae-modalidade', 'criae-cidade'):
            self.assertIn(campo, script)
        self.assertIn('context: config.pagina', script)

    def test_nao_substitui_mascote_por_inventado(self):
        page = criae_page('11972949533', '<html></html>')
        self.assertNotIn('https://images.unsplash.com', page)
        self.assertNotIn('https://placehold.co', page)


if __name__ == '__main__':
    unittest.main()
