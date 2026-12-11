"""Validações isoladas da landing Criaê e integração comercial HF285."""
from __future__ import annotations

import re
import io
import zipfile
import base64
import unittest
from pathlib import Path
from PIL import Image
from site_criae_hf285_service import criae_page, inject_criae_home
from site_production_service import gerar_pacote_producao
from site_cloudflare_publish_service import extrair_pacote_publico, criar_manifesto
from site_quote_forms import quote_form_script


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
            self.assertIn('Criaê Experience - 100', page)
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
