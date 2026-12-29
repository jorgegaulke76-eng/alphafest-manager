"""HF283: especialidades AlphaFest com SEO local e catalogo aprovado.

Renders static commercial pages without inventing prices, models, delivery dates,
photos, reviews or storing customer details in this generator.
"""
from __future__ import annotations

import html
import json
from typing import Any
from urllib.parse import quote

from site_alphafest.site_corporativo_service import _foto_leve, _numero, _usar_cabecalho_rodape_da_home
from site_alphafest.site_grafica_hf278_service import _texto_simples
from site_alphafest.site_quote_forms import quote_form_script
from site_alphafest.site_vitrine_service import selecionar_produtos_vitrine, _slug


ESPECIALIDADES_HF283 = {
    "topos-de-bolo": {
        "label": "Topos de bolo",
        "title": "Topos de bolo personalizados em Itatiba | AlphaFest",
        "h1": "Topos de bolo personalizados em Itatiba",
        "description": "Topos de bolo personalizados em Itatiba com nome, idade e tema para sua festa. Confira exemplos do catálogo AlphaFest e solicite orçamento.",
        "intro": "O topo de bolo ajuda a destacar o tema da comemoração. Conte para a AlphaFest o nome, a idade, a ocasião e a referência desejada para avaliarmos a personalização.",
        "options": ("Topo com nome e idade", "Topo temático", "Peças separadas para montagem", "Outro topo personalizado"),
        "details": (
            ("Nome, idade e tema", "Compartilhe o nome, a idade e os elementos da festa. A composição é avaliada de acordo com a referência."),
            ("Modelo e dimensões", "Informe o tamanho do bolo, o formato desejado e se precisa de peças separadas."),
            ("Arte e acabamento", "Envie a referência ou o arquivo disponível; materiais, cores e detalhes são confirmados antes da produção."),
        ),
        "help": "Informe nome, idade, tema, tamanho do bolo, quantidade e data desejada.",
        "gallery": "Topos de bolo do catálogo AlphaFest",
    },
    "papel-de-arroz": {
        "label": "Papel de arroz",
        "title": "Papel de arroz personalizado em Itatiba | AlphaFest",
        "h1": "Papel de arroz personalizado para bolos em Itatiba",
        "description": "Papel de arroz personalizado para bolos em Itatiba. Informe tema, formato e medidas, veja referências do catálogo AlphaFest e peça orçamento.",
        "intro": "Personalize a decoração do bolo com uma imagem ou tema em papel de arroz. A equipe confere a arte, o formato, as medidas e as condições de produção conforme o pedido.",
        "options": ("Imagem personalizada para bolo", "Papel de arroz redondo", "Papel de arroz retangular", "Outro formato sob consulta"),
        "details": (
            ("Arte personalizada", "Indique o tema, a mensagem e os nomes que devem aparecer na imagem."),
            ("Tamanho e formato", "Informe as medidas e se a aplicação será redonda, retangular ou em outro formato."),
            ("Orientações de aplicação", "Consulte a equipe sobre as condições de fornecimento e manuseio antes de usar no bolo."),
        ),
        "help": "Informe tema, imagem, formato, dimensões, quantidade e data desejada.",
        "gallery": "Papel de arroz no catálogo AlphaFest",
    },
    "impressao-3d": {
        "label": "Impressão 3D",
        "title": "Impressão 3D personalizada em Itatiba | AlphaFest",
        "h1": "Impressão 3D personalizada em Itatiba",
        "description": "Impressão 3D personalizada em Itatiba: chaveiros, lembranças e peças sob consulta. Veja itens reais da AlphaFest e solicite orçamento.",
        "intro": "A AlphaFest desenvolve e produz peças personalizadas por impressão 3D. Informe o que pretende fazer, as dimensões e a quantidade para avaliarmos o modelo e as opções possíveis.",
        "options": ("Chaveiros e lembranças 3D", "Miniaturas e peças decorativas", "Peça personalizada sob consulta", "Já tenho um modelo ou arquivo 3D"),
        "details": (
            ("Ideia ou modelo", "Envie uma referência e descreva onde a peça será usada; se já tiver um arquivo 3D, informe no atendimento."),
            ("Tamanho e quantidade", "Diga as medidas aproximadas, a quantidade e as cores desejadas."),
            ("Avaliação de produção", "A equipe confirma material, personalização, viabilidade, valor e prazo conforme o projeto."),
        ),
        "help": "Informe modelo ou referência, medidas, quantidade, cores e data desejada.",
        "gallery": "Impressões 3D cadastradas na AlphaFest",
    },
    "convites-papelaria": {
        "label": "Convites & papelaria",
        "title": "Convites e papelaria personalizada em Itatiba | AlphaFest",
        "h1": "Convites e papelaria personalizada em Itatiba",
        "description": "Convites e papelaria personalizada em Itatiba para aniversários, casamentos e batizados. Veja referências do catálogo AlphaFest e peça orçamento.",
        "intro": "Convites e papelaria personalizada para aniversários, casamentos, batizados e eventos especiais. Conte a ocasião, o tema e a quantidade para avaliarmos formato, arte e produção.",
        "options": ("Convite digital personalizado", "Convites impressos", "Papelaria para festa", "Outro item de papelaria"),
        "details": (
            ("Ocasião e tema", "Informe o tipo de evento, o tema, os nomes e as informações que devem aparecer no convite."),
            ("Formato e quantidade", "Diga se prefere convite digital ou impresso, o tamanho desejado e a quantidade aproximada."),
            ("Arte e acabamento", "Envie a referência ou o arquivo disponível; papel, cores e detalhes são confirmados antes da produção."),
        ),
        "help": "Informe ocasião, tema, formato, quantidade e data desejada.",
        "gallery": "Convites e papelaria do catálogo AlphaFest",
    },
    "gravacao-laser": {
        "label": "Gravação a laser",
        "title": "Gravação a laser personalizada em Itatiba | AlphaFest",
        "h1": "Gravação a laser personalizada em Itatiba",
        "description": "Gravação a laser personalizada em Itatiba em copos térmicos, brindes e peças sob consulta. Veja itens do catálogo AlphaFest e solicite orçamento.",
        "intro": "Personalização e gravação a laser de peças e brindes com acabamento preciso para projetos especiais. Informe o item, a arte desejada e a quantidade para avaliarmos a gravação.",
        "options": ("Copos e garrafas térmicas", "Brindes personalizados", "Peça personalizada sob consulta", "Outro item para gravar"),
        "details": (
            ("Item e material", "Informe qual peça será gravada e o material dela, para confirmarmos se aceita a gravação a laser."),
            ("Arte, nome ou logo", "Envie a referência, o nome ou a logo que deseja gravar e onde ela deve ficar na peça."),
            ("Quantidade e avaliação", "Diga a quantidade e a data desejada; a equipe confirma viabilidade, valor e prazo conforme o projeto."),
        ),
        "help": "Informe item, material, arte ou logo, quantidade e data desejada.",
        "gallery": "Gravação a laser no catálogo AlphaFest",
    },
}


def _produto_corresponde_hf283(item: dict, slug: str) -> bool:
    nome = _texto_simples(item.get("nome"))
    sub = _texto_simples(item.get("subcategoria"))
    categoria = _texto_simples(item.get("categoria"))
    corpus = " ".join((nome, sub, categoria))
    if slug == "topos-de-bolo":
        return any(frase in corpus for frase in ("topo de bolo", "topos de bolo", "topper de bolo", "topper bolo")) or (
            "topo" in corpus and "bolo" in corpus
        )
    if slug == "papel-de-arroz":
        return "papel de arroz" in corpus or "papel arroz" in corpus
    if slug == "impressao-3d":
        return "3d" in corpus or "impressao 3d" in _texto_simples(item.get("processos"))
    if slug == "convites-papelaria":
        return "convite" in corpus or (
            "papelaria" in corpus and "topo" not in corpus and "papel de arroz" not in corpus
        )
    if slug == "gravacao-laser":
        return "laser" in corpus or "gravacao" in corpus
    return False


def _galeria_especialidade_hf283(slug: str, produtos: Any, imagem_resolver: Any = None) -> str:
    """Only items approved for the site's product showcase, with real photos."""
    try:
        aprovados = selecionar_produtos_vitrine(produtos or [], usar_taxonomia_catalogo=False)
    except Exception:
        return ""
    cards = []
    vistos = set()
    for item in aprovados:
        if not _produto_corresponde_hf283(item, slug):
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
        src = _foto_leve(src)
        if not src:
            continue
        vistos.add(_slug(nome))
        href = "/?produto=" + quote(_slug(nome), safe="-")
        cards.append(
            '<a class="afsp-produto" href="' + html.escape(href, quote=True) + '">'
            '<img loading="lazy" decoding="async" alt="' + html.escape(nome, quote=True)
            + '" src="' + html.escape(src, quote=True) + '">'
            '<span>' + html.escape(nome) + '</span></a>'
        )
        if len(cards) >= 4:
            break
    if not cards:
        return ""
    label = html.escape(ESPECIALIDADES_HF283[slug]["gallery"])
    return (
        '<section class="afsp-galeria" aria-label="' + label + '"><h2>'
        + label + '</h2><p>Fotos de produtos do catálogo oficial. '
        'Disponibilidade, personalização e medidas são confirmadas no orçamento.</p>'
        '<div class="afsp-fotos">' + "".join(cards) + '</div></section>'
    )


def especialidade_page(slug: str, telefone: str, shell: str, *,
                       produtos: Any = None, imagem_resolver: Any = None) -> str:
    """Create a standalone, indexable page preserving official header/footer."""
    if slug not in ESPECIALIDADES_HF283:
        raise ValueError("Especialidade de site não cadastrada.")
    info = ESPECIALIDADES_HF283[slug]
    url = "https://alphafest.com.br/" + slug + "/"
    numero = _numero({"whatsapp_catalogo": telefone})
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Service",
                "name": info["h1"],
                "serviceType": info["label"] + " sob consulta",
                "provider": {"@type": "Organization", "name": "AlphaFest",
                             "url": "https://alphafest.com.br/"},
                "areaServed": {"@type": "City", "name": "Itatiba"},
                "url": url,
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "AlphaFest",
                     "item": "https://alphafest.com.br/"},
                    {"@type": "ListItem", "position": 2, "name": info["label"], "item": url},
                ],
            },
        ],
    }
    structured = json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    options = "".join('<option>' + html.escape(x) + '</option>' for x in info["options"])
    cards = "".join('<section class="afsp-card"><h2>' + html.escape(t) + '</h2><p>' + html.escape(v) + '</p></section>'
                    for t, v in info["details"])
    galeria = _galeria_especialidade_hf283(slug, produtos, imagem_resolver)
    pagina = f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(info["title"])}</title>
<meta name="description" content="{html.escape(info["description"], quote=True)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{html.escape(url, quote=True)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="{html.escape(info["title"], quote=True)}">
<meta property="og:url" content="{html.escape(url, quote=True)}">
<script type="application/ld+json">{structured}</script>
<style>
.afsp-main{{box-sizing:border-box;max-width:1100px;min-width:0;margin:0 auto;padding:34px 20px 60px;color:#173759;line-height:1.6}}
.afsp-main *{{box-sizing:border-box}}.afsp-main h1{{color:#075a9c;font-size:clamp(29px,5vw,44px);line-height:1.18;margin:0 0 16px}}
.afsp-main h2{{color:#075a9c;font-size:clamp(19px,3vw,25px);line-height:1.3;margin:0 0 12px}}
.afsp-main p{{color:#456179;margin:0 0 14px;max-width:850px}}
.afsp-kicker{{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#075a9c!important}}
.afsp-cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}}
.afsp-card{{background:#f6fbff;border:1px solid #dceaf7;border-radius:15px;padding:19px;min-width:0}}
.afsp-card h2{{font-size:18px}}.afsp-card p{{font-size:15px}}
.afsp-fotos{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:17px 0 25px}}
.afsp-produto{{display:flex;flex-direction:column;text-decoration:none;color:#075a9c;border:1px solid #d9e9f6;border-radius:12px;overflow:hidden;font-size:13px;font-weight:700}}
.afsp-produto img{{display:block;width:100%;height:158px;object-fit:contain;background:#fff}}
.afsp-produto span{{padding:10px;line-height:1.45}}
.afsp-quote{{margin-top:24px;background:#f3f9ff;border-radius:17px;border:1px solid #d6e8f6;padding:24px}}
.afsp-form{{display:grid;gap:9px;max-width:650px}}
.afsp-form label{{font-weight:700;margin-top:8px;color:#173759}}
.afsp-form input,.afsp-form select,.afsp-form textarea{{width:100%;min-height:44px;border:1px solid #9db9d2;border-radius:9px;padding:11px;font:inherit;background:#fff;color:#163759}}
.afsp-form button{{border:0;border-radius:11px;background:#075a9c;color:#fff;min-height:48px;padding:12px 16px;font-weight:800;cursor:pointer;margin-top:8px}}
.afsp-main a{{color:#075a9c}}.afsp-main a:focus-visible,.afsp-form button:focus-visible{{outline:3px solid #075a9c;outline-offset:4px}}
.afsp-note{{font-size:13px!important;color:#526e84!important}}
@media(max-width:780px){{.afsp-cards{{grid-template-columns:1fr}}.afsp-fotos{{grid-template-columns:repeat(2,minmax(0,1fr))}}.afsp-main{{padding:25px 16px 45px}}.afsp-quote{{padding:18px}}}}
@media(max-width:360px){{.afsp-fotos{{grid-template-columns:1fr}}}}
</style></head><body><header class="corp-hero"></header>
<main class="afsp-main">
<p class="afsp-kicker">AlphaFest · Itatiba/SP</p>
<h1>{html.escape(info["h1"])}</h1>
<p>{html.escape(info["intro"])}</p>
<div class="afsp-cards">{cards}</div>
{galeria}
<section class="afsp-quote" aria-labelledby="afsp-quote-heading">
<h2 id="afsp-quote-heading">Pedir orçamento de {html.escape(info["label"].lower())}</h2>
<p>{html.escape(info["help"])}</p>
<form class="afsp-form" id="corp-form">
<label for="corp-item">O que você deseja?</label>
<select id="corp-item" required><option value="">Selecione uma opção</option>{options}</select>
<label for="corp-qtd">Quantidade aproximada</label>
<input id="corp-qtd" type="number" min="1" max="100000" step="1" required>
<label for="corp-data">Data desejada (opcional)</label>
<input id="corp-data" type="date">
<label for="corp-detalhes">Tema, medidas, cores e detalhes (opcional)</label>
<textarea id="corp-detalhes" rows="4" maxlength="1500" placeholder="Descreva sua ideia ou referência"></textarea>
<button type="submit">Solicitar pelo WhatsApp</button>
<p class="afsp-note">Confira a mensagem antes de enviar pelo WhatsApp. Valor e prazo são confirmados pela equipe.</p>
</form></section>
<p><a href="/#produtos">Ver produtos do catálogo</a> · <a href="/como-encomendar/">Como encomendar</a></p>
</main><footer class="corp-simple-footer">AlphaFest · Itatiba, SP</footer>
{quote_form_script(numero, slug)}
</body></html>'''
    return _usar_cabecalho_rodape_da_home(pagina, shell)
