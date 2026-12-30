"""Pacote público de produção do site AlphaFest (motor HF44 · HF51.4 · visual HF48.3-HF4).

Gera um snapshot estático pronto para o Worker já homologado. Não altera DNS,
não cria Custom Domain e não modifica dados operacionais do Manager.
"""
from __future__ import annotations
from site_alphafest.site_metrics_service import inject_tracking

import io
import json
import re
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict

from site_alphafest.site_adsense_service import inserir_meta_adsense, gerar_ads_txt, normalizar_publisher_id
from site_alphafest.site_dicas_multicanal_service import paginas_dicas
from site_alphafest.site_posts_service import archive_pages
from site_alphafest.site_corporativo_service import balloons_page, corporate_page
from site_alphafest.site_grafica_hf278_service import grafica_page
from site_alphafest.site_especialidades_hf283_service import ESPECIALIDADES_HF283, especialidade_page
from site_alphafest.site_digital_service import digital_page
from site_alphafest.site_guias_service import guias_page
from site_alphafest.site_criae_hf285_service import criae_page
from site_alphafest.site_quote_origin import inject_quote_origin
from site_alphafest.site_quote_intake import inject_quote_intake
from site_alphafest.site_favicon_service import favicon_assets, with_favicon
from site_alphafest.site_pwa_service import inject_pwa, pwa_assets
from site_alphafest.site_whatsapp_context_service import inject_whatsapp_context
from site_alphafest.site_institucional_adsense_service import paginas_institucionais
from site_alphafest.site_imagens_hf76 import extrair_imagens_inline_hf76
from site_alphafest.site_banner_hf78 import otimizar_banner_inicial_hf78
from site_alphafest.site_imagens_remotas_hf79 import otimizar_imagens_remotas_hf79
from site_alphafest.site_mobile_imagens_hf81 import otimizar_imagens_mobile_hf81
from relatorio_peso_zip_hf172 import relatorio_entradas_hf172
from zip_assets_hf175 import escrever_asset_zip_hf175
from site_alphafest.site_redirects_hf274 import gravar_redirecionamentos_hf274

def _rastreador_pagina_interna(pagina: str, home: str) -> str:
    """Injeta o rastreador; se os Secrets não estiverem visíveis nessa etapa,
    reutiliza o script público já presente na Home, sem expor chaves privadas.
    """
    pagina = inject_tracking(pagina)
    if 'id="alphafest-site-metrics"' in pagina:
        return pagina
    existente = re.search(r'<script id="alphafest-site-metrics">.*?</script>', home, re.S)
    if not existente:
        return pagina
    return pagina.replace('</body>', existente.group(0)+'</body>', 1) if '</body>' in pagina else pagina+existente.group(0)


DOMINIO_FINAL = "alphafest.com.br"
PROJETO_WORKER = "alphafest-novo"
HOSPEDAGEM = "Cloudflare Workers · Static Assets"


def preparar_html_producao(html_site: str) -> str:
    """Acrescenta metadados públicos, SEO social e dicas de performance sem alterar o visual."""
    pagina = str(html_site or "")

    # SEO local da página inicial: melhora identificação sem mudar o visual.
    # Este preparador recebe o HTML da home; as páginas internas são geradas separadamente.
    titulo_local = "Personalizados em Itatiba | AlphaFest - Festas, Balões e Brindes"
    pagina = re.sub(
        r"(?is)<title\b[^>]*>.*?</title>",
        f"<title>{titulo_local}</title>",
        pagina,
        count=1,
    )
    descricao_local = (
        "AlphaFest: personalizados em Itatiba para festas, presentes e empresas. "
        "Kits festa, balões, brindes, gráfica rápida, impressão 3D e gravação a laser. "
        "Solicite um orçamento."
    )
    pagina = re.sub(
        r"""(?is)<meta\b(?=[^>]*\bname\s*=\s*['"]description['"])[^>]*>""",
        '<meta name="description" content="' + descricao_local + '">',
        pagina,
        count=1,
    )

    metas = []
    if 'name="robots"' not in pagina:
        metas.append('<meta name="robots" content="index,follow,max-image-preview:large">')
    if 'name="googlebot"' not in pagina:
        metas.append('<meta name="googlebot" content="index,follow,max-image-preview:large">')
    if 'rel="canonical"' not in pagina:
        metas.append(f'<link rel="canonical" href="https://{DOMINIO_FINAL}/">')
    if 'name="description"' not in pagina:
        metas.append('<meta name="description" content="AlphaFest Itatiba: personalizados, balões, gráfica rápida, brindes, impressão 3D, gravação a laser e soluções sob medida para festas, presentes e marcas.">')
    if 'property="og:url"' not in pagina:
        metas.append(f'<meta property="og:url" content="https://{DOMINIO_FINAL}/">')
    if 'property="og:locale"' not in pagina:
        metas.append('<meta property="og:locale" content="pt_BR">')
    if 'name="format-detection"' not in pagina:
        metas.append('<meta name="format-detection" content="telephone=no">')
    if 'rel="dns-prefetch" href="https://wa.me"' not in pagina:
        metas.append('<link rel="dns-prefetch" href="https://wa.me">')
    if 'name="theme-color"' not in pagina:
        metas.append('<meta name="theme-color" content="#0796e8">')
    if 'name="application-name"' not in pagina:
        metas.append('<meta name="application-name" content="AlphaFest">')
    if 'name="author"' not in pagina:
        metas.append('<meta name="author" content="AlphaFest Itatiba">')

    # HF51.5 — dados estruturados sem impacto visual. Ajuda buscadores a entenderem
    # a marca e o site oficial sem inventar endereço, telefone ou horário comercial.
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": f"https://{DOMINIO_FINAL}/#organization",
                "name": "AlphaFest",
                "alternateName": "AlphaFest Itatiba",
                "url": f"https://{DOMINIO_FINAL}/",
                "description": "Personalizados, balões, gráfica rápida, brindes, impressão 3D, gravação a laser e soluções sob medida para festas, presentes e marcas.",
            },
            {
                "@type": "WebSite",
                "@id": f"https://{DOMINIO_FINAL}/#website",
                "url": f"https://{DOMINIO_FINAL}/",
                "name": "AlphaFest",
                "inLanguage": "pt-BR",
                "publisher": {"@id": f"https://{DOMINIO_FINAL}/#organization"},
            },
            {
                "@type": "Store",
                "@id": f"https://{DOMINIO_FINAL}/#loja",
                "name": "AlphaFest - Personalizados e Balões",
                "url": f"https://{DOMINIO_FINAL}/",
                "telephone": "+55 11 97294-9533",
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "Avenida Manoel Verginio de Almeida, 442",
                    "addressLocality": "Itatiba",
                    "addressRegion": "SP",
                    "postalCode": "13251-530",
                    "addressCountry": "BR",
                },
                "areaServed": {"@type": "City", "name": "Itatiba"},
            },
        ],
    }
    schema_tag = '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False, separators=(",", ":")) + '</script>'
    if 'id="alphafest-structured-data"' not in pagina and '"@id":"https://alphafest.com.br/#organization"' not in pagina:
        schema_tag = schema_tag.replace('<script ', '<script id="alphafest-structured-data" ', 1)
        metas.append(schema_tag)

    bloco = ''.join(metas)
    if bloco:
        if "<head>" in pagina:
            pagina = pagina.replace("<head>", "<head>" + bloco, 1)
        elif "<head " in pagina:
            pos = pagina.find(">", pagina.find("<head "))
            if pos >= 0:
                pagina = pagina[: pos + 1] + bloco + pagina[pos + 1 :]

    # Imagens abaixo da dobra: decodificação assíncrona reduz bloqueio de renderização.
    # Não altera o visual e preserva imagens críticas que já usam loading=eager.
    pagina = pagina.replace('loading="lazy"', 'loading="lazy" decoding="async"')
    pagina = pagina.replace('decoding="async" decoding="async"', 'decoding="async"')

    # Blindagem: um pacote de produção nunca deve carregar marcas do staging.
    proibidos = (
        "SITE PARALELO HF40",
        "HOMOLOGAÇÃO",
        "NÃO PUBLICADO EM ALPHAFEST.COM.BR",
        "noindex,nofollow,noarchive",
    )
    for termo in proibidos:
        if termo in pagina:
            raise ValueError(f"HTML de produção contém marcador de staging: {termo}")
    return pagina


def resumo_producao(*, total_produtos: int = 0) -> Dict[str, Any]:
    return {
        "dominio_final": DOMINIO_FINAL,
        "projeto_worker": PROJETO_WORKER,
        "hospedagem": HOSPEDAGEM,
        "zona_cloudflare": "Active",
        "dns_cloudflare": True,
        "dominio_raiz_conectado": True,
        "www": "301 → alphafest.com.br",
        "indexacao": "Liberada no pacote de produção",
        "produtos_snapshot": int(total_produtos or 0),
        "rollback": "Preservado",
    }


def gerar_pacote_producao(
    html_site: str,
    *,
    total_produtos: int = 0,
    versao_manager: str = "20.4.9-I8.13.5-HF51.4",
    adsense_publisher_id: str = "",
    dicas_content: Any = None,
    dicas_whatsapp: str = "",
    posts_content: Any = None,
    corporate_products: Any = None,
    corporate_logo_src: str = '',
    corporate_image_resolver: Any = None,
) -> bytes:
    """Gera ZIP para New deployment no Worker alphafest-novo.

    O ZIP não contém comandos de DNS. A conexão do domínio é externa e manual.
    """
    html_publico = inject_pwa(inject_whatsapp_context(with_favicon(preparar_html_producao(html_site))))
    html_publico = inject_quote_origin(html_publico.replace(
        '<h3>Balões &amp; decoração</h3>',
        '<h3><a href="/baloes-personalizados/">Balões &amp; decoração</a></h3>',
        1,
    ))
    html_publico = inject_quote_intake(html_publico)
    adsense_id = normalizar_publisher_id(adsense_publisher_id)
    html_publico = inserir_meta_adsense(html_publico, adsense_id)
    tamanho_html_antes_hf76 = len(html_publico.encode("utf-8"))
    html_publico, imagens_home_hf76 = extrair_imagens_inline_hf76(html_publico)
    html_publico, imagens_home_hf76, diagnostico_banner_hf78 = otimizar_banner_inicial_hf78(
        html_publico, imagens_home_hf76
    )
    html_publico, imagens_home_hf76, diagnostico_hf79 = otimizar_imagens_remotas_hf79(
        html_publico, imagens_home_hf76
    )
    html_publico, imagens_home_hf76, diagnostico_mobile_hf81 = otimizar_imagens_mobile_hf81(
        html_publico, imagens_home_hf76
    )
    tamanho_html_depois_hf76 = len(html_publico.encode("utf-8"))
    status = resumo_producao(total_produtos=total_produtos)
    status["hf78_banner_inicial"] = diagnostico_banner_hf78
    status["hf79_imagens_remotas"] = diagnostico_hf79
    status["hf81_mobile"] = diagnostico_mobile_hf81
    status["adsense_metatag_incluida"] = bool(adsense_id)
    status["adsense_anuncios_ativados"] = False
    status["hf76_imagens_home"] = {
        "html_antes_bytes": tamanho_html_antes_hf76,
        "html_depois_bytes": tamanho_html_depois_hf76,
        "html_reducao_bytes": max(0, tamanho_html_antes_hf76 - tamanho_html_depois_hf76),
        "arquivos_separados": len(imagens_home_hf76),
        "total_bytes_imagens_originais": sum(len(v) for v in imagens_home_hf76.values()),
    }
    status.update({
        "versao_manager": versao_manager,
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
    })

    robots = f"User-agent: *\nAllow: /\nSitemap: https://{DOMINIO_FINAL}/sitemap.xml\n"
    hoje = datetime.now(timezone.utc).date().isoformat()
    paginas = paginas_dicas(dicas_content or [], whatsapp=dicas_whatsapp)
    paginas.update(paginas_institucionais())
    paginas.update(archive_pages(posts_content or [], number=dicas_whatsapp))
    paginas["criae/index.html"] = _rastreador_pagina_interna(
        criae_page(dicas_whatsapp, html_publico), html_publico,
    )
    paginas["empresas/index.html"] = _rastreador_pagina_interna(corporate_page({"whatsapp_catalogo": dicas_whatsapp}, produtos=corporate_products, imagem_resolver=corporate_image_resolver, logo_src=corporate_logo_src, site_shell_html=html_publico), html_publico)
    paginas["baloes-personalizados/index.html"] = _rastreador_pagina_interna(
        balloons_page(dicas_whatsapp, html_publico), html_publico,
    )
    # HF278: landing comercial de grafica rapida com a fonte unica do Catalogo.
    paginas["grafica-rapida/index.html"] = _rastreador_pagina_interna(
        grafica_page(dicas_whatsapp, html_publico, produtos=corporate_products,
                     imagem_resolver=corporate_image_resolver), html_publico,
    )
    # HF283: paginas próprias das três especialidades, com fotos do
    # catálogo aprovado e orçamento sob consulta.
    for slug in ESPECIALIDADES_HF283:
        paginas[f"{slug}/index.html"] = _rastreador_pagina_interna(
            especialidade_page(slug, dicas_whatsapp, html_publico,
                               produtos=corporate_products,
                               imagem_resolver=corporate_image_resolver),
            html_publico,
        )
    # AlphaFest Digital: site, vitrine de vendas e ferramentas 3D por assinatura.
    paginas["alphafest-digital/index.html"] = _rastreador_pagina_interna(
        digital_page(dicas_whatsapp, html_publico), html_publico,
    )
    # Guias e ferramentas digitais: produtos Hotmart do Jorge.
    paginas["guias-e-ferramentas/index.html"] = _rastreador_pagina_interna(
        guias_page(dicas_whatsapp, html_publico), html_publico,
    )
    guias_baloes = (
        "dicas/baloes-bubble-conheca-os-modelos-e-descubra-qual-escolher/index.html",
        "dicas/arco-de-baloes-tradicional-ou-desconstruido/index.html",
    )
    for guia in guias_baloes:
        if guia in paginas:
            paginas[guia] = paginas[guia].replace(
                '</aside>', ' <a class="cta" href="/baloes-personalizados/">Pedir orçamento de balões em Itatiba</a></aside>', 1,
            )
    # Todas as rotas realmente geradas entram no sitemap, sem URLs inventadas.
    # Os caminhos de paginação ficam individuais para indexação independente.
    urls_publicas = sorted({url[:-10] if url.endswith('index.html') else url for url in paginas})
    urls_dicas = ''.join(
        f'  <url><loc>https://{DOMINIO_FINAL}/{url}</loc><lastmod>{hoje}</lastmod></url>\n'
        for url in urls_publicas
    )
    sitemap = f'''<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url>\n    <loc>https://{DOMINIO_FINAL}/</loc>\n    <lastmod>{hoje}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>1.0</priority>\n  </url>\n{urls_dicas}</urlset>\n'''
    headers = """/assets/img/*
  Cache-Control: public, max-age=31536000, immutable
/sw.js
  Cache-Control: no-cache, no-store, must-revalidate
/manifest.webmanifest
  Cache-Control: no-cache, no-store, must-revalidate
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  X-Frame-Options: SAMEORIGIN
"""
    readme = f"""ALPHAFEST — PACOTE DE PRODUÇÃO HF51.5

Destino: Worker {PROJETO_WORKER}
Domínio principal: https://{DOMINIO_FINAL}
Hospedagem: {HOSPEDAGEM}

O QUE MUDA NESTE PACOTE
- Remove qualquer faixa/marca de homologação.
- Libera indexação pública (robots + meta robots).
- Inclui canonical e sitemap do domínio oficial.
- Mantém a mesma Fonte Única do Catálogo e os CTAs/WhatsApp homologados.
- Publica o HF51.5 · acabamento técnico final sem alterar o visual aprovado: metadados sociais, canonical, indexação, lazy loading/decodificação assíncrona e renderização eficiente dos cards.
- Inclui a Galeria autorizada/pré-selecionada, com filtros por Categoria, Subcategoria e Tema.
- Liga automaticamente cada produto aos trabalhos reais já selecionados na Galeria, sem novo cadastro.
- O carrossel usa o controle CarrosselSite do mesmo Catálogo; sem seleção, usa Destaques apenas como fallback visual.
- Organiza Produtos por Categoria → Subcategoria sem duplicar cadastro.
- Continua compatível com o motor seguro de publicação assistida HF44 pelo próprio Manager.

PUBLICAÇÃO
1. Preferencial: usar **Publicar site agora** no Manager (HF44).
2. Alternativa/rollback: Cloudflare > Workers & Pages > {PROJETO_WORKER} > New deployment > Upload static files.
3. Enviar este ZIP.
4. Confirmar https://{DOMINIO_FINAL} em desktop e celular.
5. O www já redireciona em 301 para o domínio principal.

SEGURANÇA
Este pacote NÃO altera DNS, nameservers, MX, webmail ou Custom Domains.
O rollback do DNS anterior continua documentado no kit HF41.
"""

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("index.html", html_publico)
        for caminho_img, bytes_img in sorted(imagens_home_hf76.items()):
            escrever_asset_zip_hf175(zf, caminho_img, bytes_img)
        for _favicon_path, _favicon_bytes in favicon_assets().items():
            escrever_asset_zip_hf175(zf, _favicon_path, _favicon_bytes)
        for _pwa_path, _pwa_bytes in pwa_assets().items():
            zf.writestr(_pwa_path, _pwa_bytes)
        # Não disfarçar rotas ausentes mostrando o catálogo na página 404.
        erro_404 = (
            '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,follow">'
            '<title>Página não encontrada | AlphaFest</title></head>'
            '<body style="font:16px/1.6 system-ui,Arial,sans-serif;max-width:680px;margin:10vh auto;padding:24px">'
            '<h1>Página não encontrada</h1><p>O endereço solicitado não foi localizado.</p>'
            '<p><a href="/">Voltar à página inicial</a></p></body></html>'
        )
        zf.writestr("404.html", erro_404)
        zf.writestr("robots.txt", robots)
        zf.writestr("sitemap.xml", sitemap)
        # HF170 — reutilizar exatamente as paginas que originaram o sitemap.
        # Evita regenerar conteudos e imagens na mesma publicacao; nenhuma
        # pagina e removida ou alterada por este ajuste.
        imagens_paginas_hf76 = {}
        for caminho, conteudo in sorted(paginas.items()):
            pagina_final = inject_pwa(inject_whatsapp_context(with_favicon(conteudo)))
            pagina_final = inject_quote_intake(inject_quote_origin(pagina_final))
            pagina_final, imagens_pagina = extrair_imagens_inline_hf76(pagina_final)
            imagens_paginas_hf76.update(imagens_pagina)
            zf.writestr(caminho, pagina_final)
        status["hf76_imagens_paginas_adicionais"] = {
            "arquivos_distintos": len(set(imagens_paginas_hf76) - set(imagens_home_hf76)),
            "total_bytes_originais": sum(
                len(blob) for caminho_img, blob in imagens_paginas_hf76.items()
                if caminho_img not in imagens_home_hf76
            ),
        }
        for caminho_img, bytes_img in sorted(imagens_paginas_hf76.items()):
            if caminho_img not in imagens_home_hf76:
                escrever_asset_zip_hf175(zf, caminho_img, bytes_img)
        if adsense_id:
            zf.writestr("ads.txt", gerar_ads_txt(adsense_id))
        zf.writestr("_headers", headers)
        # HF274: SEO local, URLs antigas com redirect 301 no snapshot oficial.
        gravar_redirecionamentos_hf274(zf)
        zf.writestr("README-PRODUCAO.txt", readme)
        # HF172: fotografia de tamanho antes do STATUS (que inclui o relatório).
        # Não mede rede/CDN nem altera o conteúdo publicado.
        status["hf172_peso_pacote"] = relatorio_entradas_hf172(zf.infolist())
        zf.writestr("STATUS-PRODUCAO.json", json.dumps(status, ensure_ascii=False, indent=2))
    return buffer.getvalue()
