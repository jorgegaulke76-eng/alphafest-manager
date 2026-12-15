from io import BytesIO
from zipfile import ZipFile

from site_cloudflare_publish_service import criar_manifesto, extrair_pacote_publico
from site_estudio_3d_service import carregar_estudio, estudio_page, inject_estudio_navigation, studio_asset_publico
from site_production_service import gerar_pacote_producao

HOME = (
    '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title>'
    '<style>.header{background:#0796e8}</style></head><body>'
    '<header class="header">Cabeçalho oficial AlphaFest</header>'
    '<nav class="site-nav"><div class="site-nav-in"><a href="#produtos">Produtos</a></div></nav>'
    '<main id="produtos"><h1>Catálogo</h1></main>'
    '<footer class="footer">Rodapé oficial AlphaFest</footer>'
    '</body></html>'
)


def test_estudio_usa_a_navegacao_e_o_rodape_oficiais():
    entrada, _ = carregar_estudio()
    com_atalho = inject_estudio_navigation(HOME)
    assert com_atalho.count('href="/estudio-3d/"') == 1
    assert inject_estudio_navigation(com_atalho) == com_atalho
    page = estudio_page(HOME, entrada)
    for texto in ('Cabeçalho oficial AlphaFest', 'Rodapé oficial AlphaFest',
                  '<a href="/#produtos">Produtos</a>', '<a href="/estudio-3d/">Estúdio 3D</a>',
                  'href="/impressao-3d/#afsp-quote-heading"', f'src="{entrada}"'):
        assert texto in page
    assert 'data-api-path' not in page
    assert 'data-api-path="/api"' in estudio_page(HOME, entrada, api_path="/api")


def test_pacote_e_manifesto_incluem_o_editor_e_preservam_os_destinos_publicos():
    entrada, bundles = carregar_estudio()
    pacote = gerar_pacote_producao(HOME, total_produtos=0)
    with ZipFile(BytesIO(pacote)) as zip_file:
        nomes = zip_file.namelist()
        assert set(bundles).issubset(nomes)
        assert "estudio-3d/index.html" in nomes
        assert 'https://alphafest.com.br/estudio-3d/' in zip_file.read("sitemap.xml").decode()
        assert 'href="/estudio-3d/"' in zip_file.read("index.html").decode()
        impressao = zip_file.read("impressao-3d/index.html").decode()
        assert 'href="/estudio-3d/"' in impressao
        assert 'id="corp-form"' in impressao
        assert all(caminho in nomes for caminho in ("criae/index.html", "404.html", "robots.txt"))
        assert "assets/estudio-3d/manifest.json" not in nomes
        assert all(not caminho.startswith("estudio_3d/") for caminho in nomes)
    assets, _ = extrair_pacote_publico(pacote)
    manifesto, _ = criar_manifesto(assets)
    assert entrada in manifesto
    assert "/estudio-3d/index.html" in manifesto
    assert all(f"/{arquivo}" in manifesto for arquivo in bundles)
    assert not studio_asset_publico("assets/estudio-3d/package-lock.json")
