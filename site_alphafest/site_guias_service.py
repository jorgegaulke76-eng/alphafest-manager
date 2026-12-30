"""Guias e ferramentas digitais: produtos Hotmart do Jorge no site.

Página comercial com os 7 produtos digitais publicados pelo Jorge na
Hotmart (conferidos em 2026-12-30, todos com vendas ativas). Preços são
de produto digital aprovado por ele. A compra e a entrega são feitas
pela Hotmart, no botão de cada produto.
"""
from __future__ import annotations

import html
import json

from site_alphafest.site_corporativo_service import _usar_cabecalho_rodape_da_home

# (nome, descrição curta, preço, link de vendas Hotmart)
GRUPOS_GUIAS = (
    ("Para quem imprime 3D e laser", (
        ("Impressora 3D Bambu Lab A1: Guia Completo do Zero ao Lucro",
         "Guia completo da Bambu Lab A1, do zero ao lucro com impressão 3D.",
         "R$ 29,90", "https://go.hotmart.com/M107633976M"),
        ("Laser de Diodo 10W: Guia Completo do Zero ao Lucro",
         "Guia completo do laser de diodo 10W, do zero ao lucro com gravação e corte.",
         "R$ 29,90", "https://go.hotmart.com/J107633919T"),
    )),
    ("Para o seu negócio", (
        ("100 Prompts de IA para Negócios Locais",
         "100 prompts de inteligência artificial prontos para usar no seu negócio local.",
         "R$ 29,90", "https://go.hotmart.com/K107633998C"),
        ("Kit Negócio em Dia — Gestão Completa para Pequenos Negócios",
         "Gestão completa para pequenos negócios, reunida em um kit só.",
         "R$ 29,90", "https://go.hotmart.com/W107344566K"),
        ("CAIXA EM DIA — Controle Financeiro Simples para Pequenos Negócios",
         "Controle financeiro simples para o pequeno negócio manter o caixa em dia.",
         "R$ 14,90", "https://go.hotmart.com/R107343003V"),
        ("Pedido em Dia — Controle de Pedidos para Pequenos Negócios",
         "Controle de pedidos para o pequeno negócio não perder nenhuma encomenda.",
         "R$ 14,90", "https://go.hotmart.com/F107329484U"),
        ("Preço Certo — Precificação para Pequenos Negócios",
         "Precificação para pequenos negócios: cobre o preço certo pelo seu trabalho.",
         "R$ 14,90", "https://go.hotmart.com/T107335383E"),
    )),
)

PRODUTOS_GUIAS = tuple(produto for _grupo, produtos in GRUPOS_GUIAS for produto in produtos)


def _link_hotmart(url: str) -> str:
    """URL do produto, ou "" se não for https da Hotmart."""
    url = str(url or "").strip()
    if not url.startswith("https://"):
        return ""
    host = url.split("/")[2].split("@")[-1].split(":")[0].lower()
    if host == "hotmart.com" or host.endswith(".hotmart.com"):
        return url
    return ""


def guias_page(telefone: str, shell: str) -> str:
    """Página /guias-e-ferramentas/ preservando cabeçalho/rodapé oficiais."""
    url = "https://alphafest.com.br/guias-e-ferramentas/"
    titulo = "Guias e ferramentas digitais | AlphaFest"
    descricao = ("Guias e ferramentas digitais da AlphaFest: impressão 3D com Bambu Lab A1, "
                 "laser de diodo, prompts de IA e gestão para pequenos negócios. "
                 "Compra segura pela Hotmart.")
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "ItemList",
                "name": "Guias e ferramentas digitais",
                "url": url,
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": posicao,
                        "item": {
                            "@type": "Product",
                            "name": nome,
                            "description": texto,
                            "offers": {
                                "@type": "Offer",
                                "url": link,
                                "price": preco.replace("R$ ", "").replace(".", "").replace(",", "."),
                                "priceCurrency": "BRL",
                            },
                        },
                    }
                    for posicao, (nome, texto, preco, link) in enumerate(PRODUTOS_GUIAS, start=1)
                ],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "AlphaFest",
                     "item": "https://alphafest.com.br/"},
                    {"@type": "ListItem", "position": 2, "name": "Guias e ferramentas", "item": url},
                ],
            },
        ],
    }
    structured = json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    grupos = ""
    for grupo, produtos in GRUPOS_GUIAS:
        cards = ""
        for nome, texto, preco, link in produtos:
            link = _link_hotmart(link)
            botao = (
                '<a class="afgu-cta" href="' + html.escape(link, quote=True)
                + '" target="_blank" rel="noopener noreferrer">Comprar agora</a>'
            ) if link else ""
            cards += (
                '<section class="afgu-produto"><h3>' + html.escape(nome) + '</h3>'
                '<p>' + html.escape(texto) + '</p>'
                '<p class="afgu-preco">' + html.escape(preco) + '</p>' + botao + '</section>'
            )
        grupos += (
            '<section aria-label="' + html.escape(grupo, quote=True) + '"><h2>'
            + html.escape(grupo) + '</h2><div class="afgu-cards">' + cards + '</div></section>'
        )
    pagina = f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<meta name="description" content="{html.escape(descricao, quote=True)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{html.escape(url, quote=True)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="{html.escape(titulo, quote=True)}">
<meta property="og:url" content="{html.escape(url, quote=True)}">
<script type="application/ld+json">{structured}</script>
<style>
.afsp-main{{box-sizing:border-box;max-width:1100px;min-width:0;margin:0 auto;padding:34px 20px 60px;color:#173759;line-height:1.6}}
.afsp-main *{{box-sizing:border-box}}.afsp-main h1{{color:#075a9c;font-size:clamp(29px,5vw,44px);line-height:1.18;margin:0 0 16px}}
.afsp-main h2{{color:#075a9c;font-size:clamp(19px,3vw,25px);line-height:1.3;margin:26px 0 12px}}
.afsp-main p{{color:#456179;margin:0 0 14px;max-width:850px}}
.afsp-kicker{{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#075a9c!important}}
.afgu-cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}}
.afgu-produto{{background:#fff;border:2px solid #c6e0f4;border-radius:17px;padding:22px;min-width:0;display:flex;flex-direction:column}}
.afgu-produto h3{{color:#075a9c;font-size:18px;line-height:1.35;margin:0 0 10px}}
.afgu-produto p{{font-size:15px}}
.afgu-preco{{font-size:28px;font-weight:800;color:#173759!important;margin:auto 0 6px}}
.afgu-cta{{display:inline-block;margin-top:10px;background:#075a9c;color:#fff!important;text-decoration:none;font-weight:800;border-radius:11px;padding:12px 18px;text-align:center}}
.afsp-main a{{color:#075a9c}}.afsp-main a:focus-visible{{outline:3px solid #075a9c;outline-offset:4px}}
.afsp-note{{font-size:13px!important;color:#526e84!important}}
@media(max-width:780px){{.afgu-cards{{grid-template-columns:1fr}}.afsp-main{{padding:25px 16px 45px}}}}
</style></head><body><header class="corp-hero"></header>
<main class="afsp-main">
<p class="afsp-kicker">AlphaFest · Itatiba/SP</p>
<h1>Guias e ferramentas digitais</h1>
<p>Produtos digitais criados pela AlphaFest para quem trabalha com impressão 3D e laser e para quem toca um pequeno negócio: guias completos, prompts de IA e ferramentas de gestão, caixa, pedidos e precificação.</p>
{grupos}
<p class="afsp-note">Compra segura pela Hotmart: o pagamento e a entrega do produto digital são feitos pela plataforma, no botão Comprar agora de cada item. Dúvidas: WhatsApp (11) 97294-9533.</p>
<p><a href="/alphafest-digital/">Conhecer o AlphaFest Digital</a> · <a href="/estudio-3d/">Conhecer o Estúdio 3D</a> · <a href="/#servicos">Ver todos os serviços</a></p>
</main><footer class="corp-simple-footer">AlphaFest · Itatiba, SP</footer>
</body></html>'''
    return _usar_cabecalho_rodape_da_home(pagina, shell)
