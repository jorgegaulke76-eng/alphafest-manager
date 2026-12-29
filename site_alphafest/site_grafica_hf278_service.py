"""HF278 - landing page organica de grafica rapida baseada no Catalogo AlphaFest.

A pagina e renderizada no pacote estatico, sem banco adicional ou cadastro.
Nunca cria precos, produtos, prazo, avaliacao ou pagamento automatico.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from typing import Any
from urllib.parse import quote

from site_alphafest.site_corporativo_service import _foto_leve, _numero, _usar_cabecalho_rodape_da_home
from site_alphafest.site_vitrine_service import selecionar_produtos_vitrine, _slug


URL_GRAFICA_HF278 = "https://alphafest.com.br/grafica-rapida/"


def _texto_simples(value: Any) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", str(value or "")).lower() if not unicodedata.combining(ch))


def _galeria_grafica_hf278(produtos: Any, imagem_resolver: Any = None) -> str:
    """Escolhe ate quatro fotos de produtos aprovados da categoria GRAFICA."""
    try:
        itens = selecionar_produtos_vitrine(produtos or [], usar_taxonomia_catalogo=False)
    except Exception:
        return ""
    cards = []
    vistos = set()
    for item in itens:
        categoria = _texto_simples(item.get("categoria"))
        if "grafica" not in categoria:
            continue
        nome = str(item.get("nome") or "").strip()
        src = str(item.get("imagem_principal") or "").strip()
        if not nome or not src or _slug(nome) in vistos:
            continue
        if imagem_resolver:
            try:
                src = str(imagem_resolver(src) or "")
            except Exception:
                continue
        img = _foto_leve(src)
        if not img:
            continue
        vistos.add(_slug(nome))
        href = "/?produto=" + quote(_slug(nome), safe="-")
        cards.append(
            '<a class="afg-produto" href="' + html.escape(href, quote=True) + '">'
            '<img src="' + html.escape(img, quote=True) + '" loading="lazy" decoding="async" alt="' + html.escape(nome, quote=True) + '">'
            '<span>' + html.escape(nome) + '</span></a>'
        )
        if len(cards) == 4:
            break
    if not cards:
        return ""
    return (
        '<section class="afg-galeria" aria-label="Exemplos de impressos da AlphaFest">'
        '<h2>Alguns impressos do nosso catálogo</h2>'
        '<p>Fotos de produtos realmente cadastrados na AlphaFest. '
        'Medidas, papéis, acabamentos e disponibilidade são confirmados no orçamento.</p>'
        '<div class="afg-fotos">' + "".join(cards) + '</div></section>'
    )


def grafica_page(telefone: str, shell: str, *, produtos: Any = None, imagem_resolver: Any = None) -> str:
    """HTML publico da pagina comercial, com links para o orcamento ja existente."""
    numero = _numero({"whatsapp_catalogo": telefone})
    mensagem = "Olá, AlphaFest! Gostaria de um orçamento de gráfica rápida em Itatiba. Vou informar produto, quantidade, medidas e data desejada."
    contato = "https://wa.me/" + numero + "?text=" + quote(mensagem) if numero else "/#contato"
    contato_html = html.escape(contato, quote=True)
    galeria = _galeria_grafica_hf278(produtos, imagem_resolver)
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "Service", "name": "Gráfica rápida e impressos personalizados",
         "serviceType": "Personalização e impressão de materiais gráficos sob consulta",
         "provider": {"@type": "Organization", "name": "AlphaFest", "url": "https://alphafest.com.br/"},
         "areaServed": {"@type": "City", "name": "Itatiba"}, "url": URL_GRAFICA_HF278},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "AlphaFest", "item": "https://alphafest.com.br/"},
            {"@type": "ListItem", "position": 2, "name": "Gráfica rápida", "item": URL_GRAFICA_HF278},
        ]},
    ]}
    schema_html = json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    pagina = f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gráfica rápida em Itatiba | AlphaFest</title>
<meta name="description" content="Gráfica rápida em Itatiba: adesivos, etiquetas, cartões, folders e papelaria personalizados. Veja produtos reais e solicite orçamento à AlphaFest.">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{URL_GRAFICA_HF278}">
<meta property="og:type" content="website">
<meta property="og:title" content="Gráfica rápida em Itatiba | AlphaFest">
<meta property="og:url" content="{URL_GRAFICA_HF278}">
<script type="application/ld+json">{schema_html}</script>
<style>
.afg-main{{box-sizing:border-box;max-width:1080px;margin:0 auto;padding:36px 20px 64px;min-width:0;line-height:1.65;color:#163759}}
.afg-main *{{box-sizing:border-box}}
.afg-main h1{{font-size:clamp(30px,5vw,43px);line-height:1.2;color:#075a9c;margin:0 0 18px}}
.afg-main h2{{font-size:clamp(21px,3vw,27px);line-height:1.25;color:#075a9c;margin:22px 0 12px}}
.afg-main p{{max-width:850px;color:#456179;margin:0 0 17px}}
.afg-main .afg-kicker{{font-weight:800;color:#067ec1;letter-spacing:.08em;text-transform:uppercase;font-size:12px;margin-bottom:8px}}
.afg-main a{{color:#075a9c}}
.afg-main a:focus-visible{{outline:3px solid #075a9c;outline-offset:3px}}
.afg-cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:22px 0}}
.afg-card{{min-width:0;border:1px solid #d8e8f4;background:#f7fbff;border-radius:14px;padding:20px}}
.afg-card h2{{font-size:19px;margin:0 0 10px}}
.afg-card p{{margin:0;font-size:15px}}
.afg-steps{{background:#eff8ff;padding:22px 25px;border-radius:16px;margin:25px 0}}
.afg-steps ol{{padding-left:22px;margin:8px 0}}
.afg-steps li{{margin:8px 0}}
.afg-fotos{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:18px 0}}
.afg-produto{{display:flex;flex-direction:column;gap:9px;background:#fff;border:1px solid #d6e9f5;border-radius:14px;overflow:hidden;text-decoration:none;font-size:13px;font-weight:700}}
.afg-produto img{{display:block;width:100%;height:160px;object-fit:contain;background:#fff}}
.afg-produto span{{padding:0 10px 12px;line-height:1.4}}
.afg-cta{{display:inline-flex;align-items:center;min-height:44px;padding:13px 19px;margin:14px 0 12px;border-radius:11px;background:#075a9c;color:white!important;font-weight:800;text-decoration:none}}
.afg-nota{{font-size:13px;color:#526e84!important}}
@media(max-width:760px){{.afg-cards{{grid-template-columns:1fr}}.afg-fotos{{grid-template-columns:repeat(2,minmax(0,1fr))}}.afg-main{{padding:27px 16px 48px}}}}
@media(max-width:340px){{.afg-fotos{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<header class="corp-hero"></header>
<main class="afg-main">
<p class="afg-kicker">AlphaFest · Itatiba/SP</p>
<h1>Gráfica rápida e impressos personalizados em Itatiba</h1>
<p>Precisa de impressos para seu negócio, sua festa ou uma lembrança? A AlphaFest trabalha com diferentes opções de adesivos, cartões, folders, tags e papelaria personalizada. O catálogo apresenta exemplos reais, e a equipe ajuda a escolher a configuração adequada para cada projeto.</p>
<p>O formato, a quantidade, o material e a arte fazem diferença no resultado. Por isso, cada orçamento é avaliado conforme o pedido, sem preço ou prazo automático.</p>
<div class="afg-cards">
<section class="afg-card"><h2>Adesivos, rótulos e etiquetas</h2><p>Adesivos em diferentes formatos, etiquetas e materiais para identificar embalagens, presentes, copos ou itens de festa. Informe onde a impressão será aplicada e as medidas desejadas.</p></section>
<section class="afg-card"><h2>Cartões, folders e impressos</h2><p>Cartões de visita, folders e outros materiais impressos disponíveis no catálogo. Diga a finalidade, a quantidade, o tamanho e se você já possui a arte pronta.</p></section>
<section class="afg-card"><h2>Tags e papelaria personalizada</h2><p>Tags, papelaria para eventos, avisos e detalhes personalizados com nomes, datas, cores ou identidade da marca. A equipe confirma as opções de material e acabamento.</p></section>
</div>
{galeria}
<section class="afg-steps" aria-labelledby="afg-passo"><h2 id="afg-passo">Como pedir seu orçamento</h2>
<ol><li>Escolha o tipo de impresso ou envie uma referência de produto do catálogo.</li>
<li>Informe a quantidade aproximada, as medidas e a finalidade.</li>
<li>Se tiver a arte ou logotipo, envie o arquivo e indique eventuais ajustes.</li>
<li>Informe a data desejada. A AlphaFest confirma possibilidades, valor e prazo durante o atendimento.</li></ol>
</section>
<a class="afg-cta" href="{contato_html}" {"target='_blank' rel='noopener noreferrer'" if numero else ""}>Conversar sobre meu impresso no WhatsApp</a>
<p class="afg-nota">O contato não conclui uma compra. Você poderá conferir e editar a mensagem no WhatsApp antes do envio.</p>
<p><a href="/#categorias">Ver todos os produtos da AlphaFest</a> · <a href="/como-encomendar/">Como preparar um pedido personalizado</a></p>
</main>
<footer class="corp-simple-footer">AlphaFest · Itatiba, SP</footer>
</body></html>'''
    return _usar_cabecalho_rodape_da_home(pagina, shell)
