"""AlphaFest Digital: site, vitrine de vendas e ferramentas 3D por assinatura.

Página comercial com os pacotes aprovados por Jorge em 2026-12-30
(semanal R$ 14,90, mensal R$ 39,90, anual R$ 399,00, via Mercado Pago).
O pagamento usa links de assinatura do Mercado Pago da mesma conta do
Estúdio 3D (LINKS_PAGAMENTO_DIGITAL); enquanto um link não estiver
preenchido, o botão daquele pacote cai para o WhatsApp. O WhatsApp
continua como alternativa para tirar dúvidas.
Os termos de entrega/correção/domínio ficam nas constantes abaixo para
ajuste em um único lugar.
"""
from __future__ import annotations

import html
import json
from urllib.parse import quote

from site_alphafest.site_corporativo_service import _numero, _usar_cabecalho_rodape_da_home

# Termos comerciais aprovados por Jorge em 2026-12-30.
PRAZO_ENTREGA = (
    "Vitrine de vendas: até 3 dias úteis após o cliente enviar fotos, produtos e dados. "
    "Site em modelo personalizado: até 5 dias úteis após o envio do material completo "
    "(logo, textos e fotos). Ferramentas de cálculo e precificação 3D: acesso liberado "
    "após a confirmação do pagamento."
)
PERIODO_CORRECAO = (
    "7 dias corridos após a entrega para ajustes de texto, fotos e cores dentro do modelo, "
    "sem custo. Depois disso, as alterações entram na assinatura ativa ou são orçadas à parte. "
    "Mudança de modelo ou de estrutura não é correção: é um novo projeto."
)
REGISTRO_BR_URL = "https://registro.br/"

# Programa de indicação aprovado por Jorge em 2026-12-30: sem custo e sem
# sistema novo — controle manual pelo WhatsApp.
INDICACAO_TEXTO = (
    "Cliente ativo do AlphaFest Digital que indicar outro cliente ganha "
    "1 mês grátis no seu plano quando a pessoa indicada assinar. "
    "Para valer, quem foi indicado menciona o nome de quem indicou no "
    "WhatsApp da AlphaFest ao assinar. Simples assim: você indica, seu "
    "amigo entra para o digital e você ganha um mês por nossa conta."
)

PLANOS_DIGITAL = (
    ("semanal", "Semanal", "R$ 14,90", "por semana", "Para testar sem compromisso longo."),
    ("mensal", "Mensal", "R$ 39,90", "por mês", "O equilíbrio para manter seu negócio no digital."),
    ("anual", "Anual", "R$ 399,00", "por ano", "Sai por cerca de R$ 33 por mês."),
)

# Links de assinatura do Mercado Pago (conta alphafesti@gmail.com), um por
# pacote, criados no painel do Mercado Pago em 2026-12-30 com os nomes
# "AlphaFest Digital Semanal/Mensal/Anual" e os valores de PLANOS_DIGITAL.
# Vazio = botão cai para o WhatsApp. Só URLs https do Mercado Pago
# (mercadopago.* ou o encurtador oficial mpago.la) são aceitas.
LINKS_PAGAMENTO_DIGITAL = {
    "semanal": "https://mpago.la/1w8gJah",
    "mensal": "https://mpago.la/1JhFdtM",
    "anual": "https://mpago.la/2o1k1vW",
}


def _link_pagamento(slug: str) -> str:
    """URL do link de assinatura do pacote, ou "" se ainda não configurado."""
    url = str(LINKS_PAGAMENTO_DIGITAL.get(slug, "") or "").strip()
    if not url.startswith("https://"):
        return ""
    host = url.split("/")[2].split("@")[-1].split(":")[0].lower()
    if host == "mpago.la" or host == "mercadopago.com.br" or host.endswith(".mercadopago.com.br"):
        return url
    return ""

SERVICOS_DIGITAL = (
    ("Site do seu negócio",
     "Site em modelo personalizado com a identidade da sua empresa: nome, cores, logo e informações de contato."),
    ("Vitrine de vendas online",
     "Seus produtos com fotos e descrição em uma vitrine online, com botão de pedido direto para o seu WhatsApp."),
    ("Cálculo e precificação 3D",
     "Ferramentas de cálculo e precificação de impressão 3D para você vender com lucro, sem chute no preço."),
    ("Suporte pelo WhatsApp",
     "Atendimento pelo WhatsApp para contratar, tirar dúvidas e pedir ajustes dentro do período de correção."),
)


def _condicoes_html() -> str:
    itens = []
    if PRAZO_ENTREGA:
        itens.append(("Prazo de entrega", PRAZO_ENTREGA))
    if PERIODO_CORRECAO:
        itens.append(("Período de correção", PERIODO_CORRECAO))
    itens.append((
        "Domínio e hospedagem",
        'O domínio (o endereço do seu site) é do cliente, pago por ele diretamente no '
        '<a href="' + REGISTRO_BR_URL + '" target="_blank" '
        'rel="noopener noreferrer">registro.br</a>, para ficar no nome dele. '
        'A AlphaFest orienta o registro e faz a ligação do domínio com o site. '
        'A hospedagem está inclusa enquanto a assinatura estiver ativa; se cancelar, '
        'o site sai do ar e o domínio continua do cliente.',
    ))
    itens.append((
        "Pagamento dos pacotes",
        "Os pacotes semanal, mensal e anual são pagos via Mercado Pago, "
        "no botão Assinar de cada pacote. Depois de assinar, chame a AlphaFest "
        "no WhatsApp para enviar o material e começar a entrega. Dúvidas antes "
        "de contratar também são pelo WhatsApp.",
    ))
    cards = "".join(
        '<section class="afsp-card"><h3>' + html.escape(t) + '</h3><p>'
        + (v if "<a " in v else html.escape(v)) + '</p></section>'
        for t, v in itens
    )
    return (
        '<section aria-labelledby="afdg-condicoes"><h2 id="afdg-condicoes">Condições</h2>'
        '<div class="afsp-cards afdg-cards-2">' + cards + '</div></section>'
    )


def _indicacao_html(numero: str) -> str:
    mensagem = ("Olá, AlphaFest! Sou cliente do AlphaFest Digital e quero indicar "
                "um amigo para assinar. Como funciona o mês grátis?")
    href_whats = ("https://wa.me/" + numero + "?text=" + quote(mensagem)) if numero else "#"
    return (
        '<section aria-labelledby="afdg-indicacao"><h2 id="afdg-indicacao">Indique e ganhe</h2>'
        '<p>' + html.escape(INDICACAO_TEXTO) + '</p>'
        '<p><a class="afdg-cta" href="' + html.escape(href_whats, quote=True)
        + '">Indicar pelo WhatsApp</a></p>'
        '<p class="afsp-note">WhatsApp (11) 97294-9533. O mês grátis é creditado '
        'no plano de quem indicou após a confirmação da assinatura do indicado.</p>'
        '</section>'
    )


def digital_page(telefone: str, shell: str) -> str:
    """Página /alphafest-digital/ preservando cabeçalho/rodapé oficiais."""
    url = "https://alphafest.com.br/alphafest-digital/"
    numero = _numero({"whatsapp_catalogo": telefone})
    titulo = "AlphaFest Digital: site, vitrine de vendas e ferramentas 3D | AlphaFest"
    descricao = ("AlphaFest Digital: criação de site, vitrine de vendas online e ferramentas "
                 "de cálculo e precificação 3D. Pacotes semanal, mensal e anual.")
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Service",
                "name": "AlphaFest Digital — seu negócio no digital",
                "serviceType": "Criação de site, vitrine de vendas online e ferramentas de cálculo e precificação de impressão 3D",
                "provider": {"@type": "Organization", "name": "AlphaFest",
                             "url": "https://alphafest.com.br/"},
                "url": url,
                "offers": [
                    {"@type": "Offer", "name": "Pacote " + nome.lower(),
                     "price": preco.replace("R$ ", "").replace(".", "").replace(",", "."),
                     "priceCurrency": "BRL"}
                    for _slug, nome, preco, _periodo, _nota in PLANOS_DIGITAL
                ],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "AlphaFest",
                     "item": "https://alphafest.com.br/"},
                    {"@type": "ListItem", "position": 2, "name": "AlphaFest Digital", "item": url},
                ],
            },
        ],
    }
    structured = json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    servicos = "".join(
        '<section class="afsp-card"><h3>' + html.escape(t) + '</h3><p>' + html.escape(v) + '</p></section>'
        for t, v in SERVICOS_DIGITAL
    )
    planos = ""
    for slug, nome, preco, periodo, nota in PLANOS_DIGITAL:
        mensagem = ("Olá, AlphaFest! Quero contratar o AlphaFest Digital no pacote "
                    + nome.lower() + " (" + preco + " " + periodo + "). Pode me passar os detalhes?")
        href_whats = ("https://wa.me/" + numero + "?text=" + quote(mensagem)) if numero else "#"
        link = _link_pagamento(slug)
        if link:
            botoes = (
                '<a class="afdg-cta" href="' + html.escape(link, quote=True)
                + '" target="_blank" rel="noopener noreferrer">Assinar agora</a>'
                '<p class="afdg-duvidas"><a href="' + html.escape(href_whats, quote=True)
                + '">Tirar dúvidas no WhatsApp</a></p>'
            )
        else:
            botoes = ('<a class="afdg-cta" href="' + html.escape(href_whats, quote=True)
                      + '">Contratar pelo WhatsApp</a>')
        planos += (
            '<section class="afdg-plano"><h3>' + html.escape(nome) + '</h3>'
            '<p class="afdg-preco">' + html.escape(preco)
            + ' <span>' + html.escape(periodo) + '</span></p>'
            '<p>' + html.escape(nota) + '</p>' + botoes + '</section>'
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
.afsp-cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}}
.afdg-cards-2{{grid-template-columns:repeat(2,minmax(0,1fr))}}
.afsp-card{{background:#f6fbff;border:1px solid #dceaf7;border-radius:15px;padding:19px;min-width:0}}
.afsp-card h3{{color:#075a9c;font-size:18px;margin:0 0 8px}}.afsp-card p{{font-size:15px}}
.afdg-planos{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}}
.afdg-plano{{background:#fff;border:2px solid #c6e0f4;border-radius:17px;padding:22px;text-align:center;min-width:0}}
.afdg-plano h3{{color:#075a9c;font-size:20px;margin:0 0 10px}}
.afdg-preco{{font-size:32px;font-weight:800;color:#173759!important;margin:0 0 6px}}
.afdg-preco span{{font-size:14px;font-weight:600;color:#456179}}
.afdg-cta{{display:inline-block;margin-top:10px;background:#075a9c;color:#fff!important;text-decoration:none;font-weight:800;border-radius:11px;padding:12px 18px}}
.afdg-duvidas{{margin:10px 0 0;font-size:14px}}
.afsp-main a{{color:#075a9c}}.afsp-main a:focus-visible{{outline:3px solid #075a9c;outline-offset:4px}}
.afsp-note{{font-size:13px!important;color:#526e84!important}}
@media(max-width:780px){{.afsp-cards,.afdg-cards-2,.afdg-planos{{grid-template-columns:1fr}}.afsp-main{{padding:25px 16px 45px}}}}
</style></head><body><header class="corp-hero"></header>
<main class="afsp-main">
<p class="afsp-kicker">AlphaFest · Itatiba/SP</p>
<h1>AlphaFest Digital — seu negócio no digital</h1>
<p>A AlphaFest cria o site da sua empresa, monta sua vitrine de vendas online para você mostrar seus produtos e receber pedidos no seu WhatsApp, e oferece ferramentas de cálculo e precificação para quem trabalha com impressão 3D vender com lucro. Tudo em pacotes semanais, mensais ou anuais, sem exagero no preço.</p>
<div class="afsp-cards afdg-cards-2">{servicos}</div>
<section aria-labelledby="afdg-planos"><h2 id="afdg-planos">Pacotes</h2>
<div class="afdg-planos">{planos}</div>
<p class="afsp-note">Pagamento via Mercado Pago, no botão Assinar de cada pacote. Dúvidas: WhatsApp (11) 97294-9533.</p>
</section>
{_condicoes_html()}
{_indicacao_html(numero)}
<section aria-labelledby="afdg-guias"><h2 id="afdg-guias">Guias e ferramentas</h2>
<p>Também temos guias e ferramentas digitais prontos para comprar: impressão 3D com Bambu Lab A1, laser de diodo, prompts de IA e gestão para pequenos negócios. <a href="/guias-e-ferramentas/">Ver guias e ferramentas</a>.</p></section>
<p><a href="/estudio-3d/">Conhecer o Estúdio 3D</a> · <a href="/#servicos">Ver todos os serviços</a></p>
</main><footer class="corp-simple-footer">AlphaFest · Itatiba, SP</footer>
</body></html>'''
    return _usar_cabecalho_rodape_da_home(pagina, shell)
