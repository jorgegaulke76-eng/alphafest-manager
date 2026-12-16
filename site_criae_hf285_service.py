"""HF285 - Criaê, experiência AlphaFest para eventos.
Página pública e chamada da Home. Apenas conteúdo, sem publicação ou persistência.
"""
from __future__ import annotations
import base64
import html
import json
import re
from pathlib import Path
from urllib.parse import quote
from site_corporativo_service import _numero, _usar_cabecalho_rodape_da_home
from site_quote_forms import quote_form_script
from site_criae_3d_icons import icone_3d
from site_criae_brand_service import CRIAE_BRAND, criae_historia_html

CRIAE_URL = CRIAE_BRAND.url_atual
PACOTES = (("MINI", 30, "#ffdc4e"), ("FUN", 50, "#37bbe9"),
           ("PLUS", 70, "#a176e3"), ("EXPERIENCE", 100, "#ff9b54"))


def _imagem_oficial(caminho: str) -> str:
    """Usa arquivo existente. Não cria logos ou versões novas dos mascotes."""
    p = Path(__file__).resolve().parent / caminho
    if not p.is_file() or p.suffix.lower() not in {".png", ".webp"}:
        return ""
    tipo = "png" if p.suffix.lower() == ".png" else "webp"
    return "data:image/" + tipo + ";base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def inject_criae_home(page: str) -> str:
    """Apresenta a novidade e põe o Criaê no menu, sem links duplicados."""
    if 'id="criae-alphafest"' in page:
        return page
    bloco = """<style id="hf286-criae-home">
#criae-alphafest{background:linear-gradient(120deg,#eef8ff,#fff);padding:36px 20px;color:#163759}
#criae-alphafest .ac-in{max-width:1120px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:24px;flex-wrap:wrap}
#criae-alphafest strong{font-size:12px;color:#1166a8;letter-spacing:.06em;font-weight:800}
#criae-alphafest h2{font-size:clamp(23px,3vw,32px);margin:6px 0 10px;color:#075a9c;line-height:1.25}
#criae-alphafest p{max-width:650px;margin:0;color:#42617a;line-height:1.55}
#criae-alphafest a{display:inline-flex;align-items:center;min-height:46px;padding:13px 21px;border-radius:12px;background:#0b79cf;color:#fff;text-decoration:none;font-weight:700}
#criae-alphafest a:focus-visible{outline:3px solid #075a9c;outline-offset:3px}
</style><section id="criae-alphafest" aria-labelledby="ac-home-title"><div class="ac-in">
<div><strong>ALPHAFEST · OFICINAS PARA EVENTOS</strong><h2 id="ac-home-title">CRIAÊ Oficinas Personalizadas: cada convidado cria a própria lembrança</h2>
<p>Personalização ao vivo para aniversários, casamentos, escolas, feiras e empresas, com personagens, cenários e peças escolhidas pelos convidados.</p></div>
<a href="/criae/">Conhecer o CRIAÊ Oficinas Personalizadas</a></div></section>"""
    pos = page.find('<main class="main" id="produtos">')
    if pos < 0:
        pos = page.find('</main>')
    if pos < 0:
        pos = page.find('</body>')
    if pos >= 0:
        page = page[:pos] + bloco + page[pos:]
    m = re.search(r'(<nav class="site-nav"[^>]*>\s*<div class="site-nav-in"[^>]*>)(.*?)(</div>\s*</nav>)', page, re.S)
    if m and 'href="/criae/"' not in m.group(2):
        page = page[:m.start(3)] + '<a href="/criae/">CRIAÊ Oficinas Personalizadas</a>' + page[m.start(3):]
    return page


def criae_page(telefone: str, shell: str) -> str:
    """Página SEO com shell original e formulário do fluxo AlphaFest."""
    numero = _numero({"whatsapp_catalogo": telefone})
    wa = ("https://wa.me/" + numero + "?text=" +
          quote("Olá, AlphaFest! Gostaria de contratar o Criaê para meu evento.")) if numero else "/#contato"
    logo = _imagem_oficial("assets/criae/criae_logo_oficial.webp")
    mascotes = _imagem_oficial("assets/mascotes/thu_fox_hero.webp")
    # A falta do asset novo não autoriza recompor a marca: título textual apenas.
    logo_html = ('<img class="ac-logo" src="' + html.escape(logo, quote=True)
                 + '" alt="Logotipo oficial Criaê - Uma Experiência AlphaFest" width="230" height="230">') if logo else '<div class="ac-title-logo">CRIAÊ<span>Oficinas Personalizadas</span></div>'
    mascote_html = ('<img class="ac-mascote" src="' + html.escape(mascotes, quote=True)
                    + '" alt="Thu e Fox, mascotes oficiais AlphaFest" width="460" height="484" loading="lazy">') if mascotes else ''
    # Artes comerciais aprovadas no chat, preservadas sem recompor logo ou mascotes.
    def painel_visual(chave: str, descricao: str) -> str:
        img = _imagem_oficial("assets/criae/catalogo/" + chave + ".webp")
        if not img:
            return ""
        return (
            '<figure class="ac-catalogo-fig"><img src="' + html.escape(img, quote=True)
            + '" alt="' + html.escape(descricao, quote=True)
            + '" width="720" height="1018" loading="lazy" decoding="async"></figure>'
        )

    visuais = {
        "capa": painel_visual("capa", "Catálogo CRIAÊ Oficinas Personalizadas com apresentação das experiências"),
        "produtos-1": painel_visual("produtos-1", "Camisetas, bonés e nécessaires da oficina CRIAÊ"),
        "produtos-2": painel_visual("produtos-2", "Ecobags e canecas de porcelana e polímero CRIAÊ"),
        "como-funciona": painel_visual("como-funciona", "Quatro etapas de participação na oficina CRIAÊ"),
        "click-conecta": painel_visual("click-conecta", "CRIAÊ Click Conecta: escolha de bases, letras e acessórios de chaveiro"),
        "pacotes": painel_visual("pacotes", "Formatos Flex, Mini, Fun, Plus, Experience e MIX da oficina CRIAÊ"),
        "contato": painel_visual("contato", "Como contratar as experiências CRIAÊ na AlphaFest"),
    }

    cards_pacotes = "".join(
        '<article class="ac-pacote"><h3>Criaê ' + nome.title() + '</h3>'
        '<p><strong>' + str(qtd) + ' participantes</strong></p>'
        '<p>Valor sob consulta</p></article>'
        for nome, qtd, _ in PACOTES
    )
    dados = {"@context":"https://schema.org","@graph":[
        {"@type":"Service","name":"CRIAÊ Oficinas Personalizadas",
         "serviceType":"Oficina de personalização ao vivo em eventos",
         "provider":{"@type":"Organization","name":"AlphaFest","url":"https://alphafest.com.br/"},
         "areaServed":{"@type":"City","name":"Itatiba"},"url":CRIAE_URL},
        {"@type":"BreadcrumbList","itemListElement":[
            {"@type":"ListItem","position":1,"name":"AlphaFest","item":"https://alphafest.com.br/"},
            {"@type":"ListItem","position":2,"name":"CRIAÊ Oficinas Personalizadas","item":CRIAE_URL}]}
    ]}
    structured = json.dumps(dados, ensure_ascii=False, separators=(",",":")).replace("<","\\u003c")
    pagina = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CRIAÊ Oficinas Personalizadas em Itatiba | AlphaFest</title>
<meta name="description" content="CRIAÊ Oficinas Personalizadas da AlphaFest: personalização ao vivo para aniversários, casamentos, feiras, escolas e eventos corporativos. Cada convidado monta a própria estampa.">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="__CRIAE_CANONICAL__">
<meta name="theme-color" content="#0760b9">
<meta property="og:type" content="website"><meta property="og:locale" content="pt_BR">
<meta property="og:title" content="CRIAÊ Oficinas Personalizadas | AlphaFest">
<meta property="og:url" content="__CRIAE_CANONICAL__">
<script type="application/ld+json">__JSON__</script>
<style>
/* HF286: Criae visual alinhado ao site */
/* A página usa o mesmo padrão tipográfico e de cards das especialidades AlphaFest. */
.ac,.ac *{box-sizing:border-box}
.ac{max-width:1100px;min-width:0;margin:0 auto;padding:34px 20px 60px;color:#173759;line-height:1.6;background:transparent;font-family:inherit}
.ac .wrap{max-width:none;margin:0;padding:0}
.ac h1{color:#075a9c;font-size:clamp(29px,5vw,44px);line-height:1.18;margin:0 0 16px}
.ac h2{color:#075a9c;font-size:clamp(19px,3vw,25px);line-height:1.3;margin:0 0 12px}
.ac h3{color:#075a9c;font-size:18px;line-height:1.3;margin:0 0 10px}
.ac p{color:#456179;line-height:1.6;margin:0 0 14px}
.ac .ac-hero{padding:0 0 28px;background:transparent;color:#173759}
.ac .ac-hero .wrap{display:grid;grid-template-columns:minmax(0,1fr) 255px;gap:30px;align-items:center}
.ac .ac-hero h1{color:#075a9c}
.ac .ac-hero p{color:#456179;font-size:16px;max-width:760px}
.ac .ac-kicker{display:block;font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#075a9c;margin-bottom:12px}
.ac .ac-logo{display:block;width:100%;max-width:255px;height:auto;margin:0 auto}
.ac .ac-title-logo{font-weight:800;font-size:36px;color:#075a9c;text-align:center}
.ac .ac-title-logo span{display:block;font-size:15px;margin-top:6px}
.ac .btn{display:inline-flex;align-items:center;justify-content:center;min-height:46px;border-radius:11px;background:#075a9c;color:#fff!important;padding:12px 19px;font-size:15px;font-weight:800;text-decoration:none!important;margin:4px 0}
.ac .btn.white{background:#075a9c;color:#fff!important}
.ac a{color:#075a9c}.ac a:focus-visible,.ac button:focus-visible{outline:3px solid #075a9c;outline-offset:4px}
.ac .ac-section{padding:24px 0 26px;border-top:1px solid #dceaf7;background:transparent}
.ac .ac-intro{font-size:16px;max-width:850px;margin-bottom:19px;color:#456179}
.ac .ac-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.ac .ac-card{background:#f6fbff;border:1px solid #dceaf7;border-radius:15px;padding:19px;min-width:0;box-shadow:none}
.ac .ac-card p{font-size:15px;margin:0}
.ac .ac-3d-visual{display:flex;align-items:center;justify-content:flex-start;height:96px;max-width:104px;margin:0 0 10px;background:transparent}
.ac .ac-3d-icon{display:block;flex-shrink:0;max-width:100%;height:auto;filter:drop-shadow(0 3px 4px #114b7830)}
.ac .ac-3d-step{height:88px;margin-bottom:7px}
@media (prefers-reduced-motion: no-preference){.ac .ac-card:hover .ac-3d-icon,.ac .ac-step:hover .ac-3d-icon{transform:translateY(-2px);transition:transform .2s ease}}

.ac .ac-number{display:block;font-size:11px;font-weight:800;color:#39749f;letter-spacing:.08em;margin-bottom:10px}
.ac .ac-steps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.ac .ac-step{background:#f6fbff;border:1px solid #dceaf7;border-radius:15px;padding:18px;min-width:0}
.ac .ac-step b{display:block;color:#075a9c;font-size:18px;margin-bottom:8px}
.ac .ac-step p{font-size:14px;margin:0}
.ac .ac-pills{display:flex;flex-wrap:wrap;gap:9px}
.ac .ac-pill{border-radius:9px;border:1px solid #dceaf7;background:#f6fbff;padding:8px 12px;color:#365d7d;font-weight:600;font-size:14px}
.ac .ac-packages{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.ac .ac-pacote{background:#f6fbff;border:1px solid #dceaf7;border-radius:15px;padding:19px;min-width:0}
.ac .ac-pacote h3{font-size:18px}.ac .ac-pacote strong{font-size:24px;color:#075a9c}.ac .ac-pacote p{font-size:14px;margin:8px 0 0}
.ac .ac-catalogo-visuais{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;align-items:start;margin:20px auto 7px}
.ac .ac-catalogo-visuais.single{grid-template-columns:minmax(0,1fr);max-width:520px}
.ac .ac-catalogo-fig{padding:9px;margin:0;background:#f6fbff;border:1px solid #dceaf7;border-radius:16px;overflow:hidden;box-shadow:0 4px 14px #0b4d8120}
.ac .ac-catalogo-fig img{display:block;width:100%;height:auto;border-radius:9px}
.ac .ac-products .ac-card{min-height:145px}.ac .ac-3d-workshop{background:linear-gradient(120deg,#eef8ff,#fff)}.ac .ac-3d-package-note{margin-top:16px;padding:17px 20px;background:#edf7ff;border:1px solid #d6e8f6;border-radius:15px}.ac .ac-3d-package-note strong{color:#075a9c}.ac .ac-3d-package-note p{margin:5px 0 0}.ac .ac-formats .ac-card{background:#eff8ff}.ac .ac-show{display:grid;grid-template-columns:minmax(0,1fr) 245px;gap:24px;align-items:center}
.ac .ac-mascote{display:block;width:100%;max-width:245px;height:auto;margin:0 auto}
.ac .ac-note{color:#526e84;font-size:13px;margin:13px 0 0}
/* História e mascotes: mesma largura, cards e azul das especialidades AlphaFest. */
.ac #historia{scroll-margin-top:105px}
.ac .ac-story-link{display:inline-flex;align-items:center;margin:8px 0 4px 14px;min-height:40px;font-weight:700;text-underline-offset:3px}
.ac .ac-story-layout{display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:22px;align-items:center}
.ac .ac-story-copy>p{max-width:710px}
.ac .ac-story-question{font-size:18px;font-weight:750;color:#075a9c;margin:9px 0 17px;line-height:1.5}
.ac .ac-story-quote{border-left:4px solid #075a9c;background:#f3f9ff;border-radius:0 9px 9px 0;padding:14px 17px;margin:19px 0;color:#17466f;font-weight:750;font-size:17px}
.ac .ac-story-signature{font-size:14px;color:#075a9c;font-weight:800}
.ac .ac-story-visual{background:#f6fbff;border:1px solid #dceaf7;border-radius:16px;min-height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:16px 12px;overflow:hidden;position:relative}
.ac .ac-story-visual::before,.ac .ac-story-visual::after{content:"";position:absolute;z-index:0;border-radius:100%;pointer-events:none}
.ac .ac-story-visual::before{width:58px;height:58px;background:#e3f4ff;left:8px;top:20px}
.ac .ac-story-visual::after{width:29px;height:29px;background:#fdf0d1;right:20px;top:35px}
.ac .ac-story-mascots{position:relative;z-index:1}
.ac .ac-story-mascots .ac-mascote{width:100%;height:auto;max-width:230px;transform:rotate(-2deg);transform-origin:50% 100%}
.ac .ac-story-visual-caption{font-size:12px;text-align:center;color:#476985;position:relative;z-index:1;margin-top:5px;max-width:210px}
.ac .ac-story-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:22px}
.ac .ac-story-card{background:#f6fbff;border:1px solid #dceaf7;border-radius:15px;padding:18px}
.ac .ac-story-card h3{margin:5px 0 7px;font-size:17px}
.ac .ac-story-card p{font-size:14px;margin:0}
.ac .ac-story-icon{height:74px;display:flex;align-items:center}
.ac .ac-show .ac-mascote{transform:rotate(2deg);transform-origin:50% 100%}
@media (prefers-reduced-motion:no-preference){.ac .ac-story-visual:hover .ac-mascote{transform:rotate(0deg) translateY(-3px);transition:transform .25s ease}}

.ac .ac-quote{padding:24px;background:#f3f9ff;border:1px solid #d6e8f6;border-radius:17px;margin-top:23px}
.ac .ac-quote-grid{display:block}
.ac .ac-form{display:grid;gap:9px;max-width:650px;background:transparent;border:0;padding:8px 0 0}
.ac .ac-form label{display:block;color:#173759;font-weight:700;font-size:15px;margin-top:8px}
.ac .ac-form select,.ac .ac-form input,.ac .ac-form textarea{width:100%;min-height:44px;border:1px solid #9db9d2;border-radius:9px;padding:11px;font:inherit;background:#fff;color:#163759}
.ac .ac-form button{background:#075a9c;color:#fff;border:0;border-radius:11px;min-height:48px;padding:12px 16px;font-size:15px;font-weight:800;cursor:pointer;margin-top:8px}
.ac .ac-form .ac-note{font-size:13px}
@media(max-width:780px){
  .ac{padding:25px 16px 45px}
  .ac .ac-hero .wrap,.ac .ac-show{grid-template-columns:1fr}
  .ac .ac-story-layout{grid-template-columns:1fr}
  .ac .ac-story-visual{min-height:250px;max-width:340px}
  .ac .ac-story-mascots .ac-mascote{max-width:200px}
  .ac .ac-story-cards{grid-template-columns:1fr}
  .ac .ac-story-link{display:inline-flex;margin-left:0}
  .ac .ac-logo{max-width:220px;margin:10px 0 0}
  .ac .ac-mascote{max-width:215px;margin:10px 0}
  .ac .ac-catalogo-visuais{grid-template-columns:minmax(0,1fr)}
  .ac .ac-catalogo-visuais.single{max-width:440px}
  .ac .ac-grid{grid-template-columns:1fr}
  .ac .ac-steps,.ac .ac-packages{grid-template-columns:repeat(2,minmax(0,1fr))}
  .ac .ac-quote{padding:18px}
}
@media(max-width:520px){
  .ac .ac-steps,.ac .ac-packages{grid-template-columns:1fr}
  .ac .ac-pills{gap:7px}
  .ac .ac-pill{font-size:13px}
}
</style></head><body><header class="corp-hero"></header><main class="ac">
<section class="ac-hero"><div class="wrap">
<div><div class="ac-kicker">ALPHAFEST · ITATIBA/SP · OFICINAS PARA EVENTOS</div>
<h1>CRIAÊ Oficinas Personalizadas</h1>
<p>Em aniversários, casamentos, feiras, escolas e eventos corporativos, cada convidado escolhe desenhos, monta a composição e leva uma lembrança exclusiva.</p>
<a class="btn" href="#orcamento">Levar o Criaê para meu evento</a><a class="ac-story-link" href="https://www.instagram.com/criaeoficinaspersonalizadas/" target="_blank" rel="noopener noreferrer" aria-label="Instagram oficial do CRIAÊ Oficinas Personalizadas">Instagram do CRIAÊ</a><a class="ac-story-link" href="#historia">Conheça nossa história</a></div>
<div>__LOGO__</div></div></section>
__HISTORIA__
<section class="ac-section" id="catalogo-visual"><div class="wrap"><h2>O CRIAÊ em imagens</h2>
<p class="ac-intro">Conheça as possibilidades de criação para festas, escolas e eventos. Veja a proposta visual e descubra os formatos de participação.</p>
<div class="ac-catalogo-visuais single">__ARTE_CAPA__</div></div></section>
<section class="ac-section white" id="modalidades"><div class="wrap">
<h2>Três maneiras de criar</h2><p class="ac-intro">As coleções e os elementos são combinados com quem contrata. Cada convidado escolhe onde posicionar os desenhos.</p>
<div class="ac-grid">
<article class="ac-card"><div class="ac-3d-visual">__ICON_LIVRE__</div><span class="ac-number">01 · CRIAÇÃO LIVRE</span><h3>Peça em branco</h3><p>Uma base livre para escolher pets, personagens, objetos e acessórios e montar do zero.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_CONTORNO__</div><span class="ac-number">02 · CONTORNO PRONTO</span><h3>Silhueta pré-estampada</h3><p>O contorno já aparece na peça e o participante preenche ou complementa a cena.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_CENARIO__</div><span class="ac-number">03 · CENÁRIO PRONTO</span><h3>Cenário pré-estampado</h3><p>Casa, quarto, floresta ou paisagem recebem personagens e elementos escolhidos na hora.</p></article>
</div></div></section>
<section class="ac-section white" id="pecas"><div class="wrap">
<h2>Escolha sua lembrança</h2>
<p class="ac-intro">Duas experiências CRIAÊ: personalização de seis tipos de peças e montagem criativa de chaveiros 3D. Modelos, superfícies e técnicas são definidos conforme a oficina.</p>
<div class="ac-grid ac-products">
<article class="ac-card"><div class="ac-3d-visual">__ICON_CAMISETA__</div><span class="ac-number">01 · TÊXTIL</span><h3>Camisetas</h3><p>Modelos e tamanhos definidos com antecedência. Personalização adequada ao tecido escolhido.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_BONE__</div><span class="ac-number">02 · ACESSÓRIOS</span><h3>Bonés</h3><p>Aplicação na área compatível com o modelo e sua estrutura.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_NECESSAIRE__</div><span class="ac-number">03 · ALGODÃO</span><h3>Nécessaires</h3><p>Nécessaires de algodão, no mesmo estilo da ecobag, com área para personalização.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_ECOBAG__</div><span class="ac-number">04 · ALGODÃO</span><h3>Ecobags</h3><p>Sacolas de algodão para escolher estampas, elementos e composições.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_PORCELANA__</div><span class="ac-number">05 · SUBLIMAÇÃO</span><h3>Canecas de porcelana</h3><p>Peças com superfície própria para sublimação. A equipe executa a aplicação.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_POLIMERO__</div><span class="ac-number">06 · SUBLIMAÇÃO</span><h3>Canecas de polímero</h3><p>Opção leve, com compatibilidade de material e equipamento verificada antes do evento.</p></article>
</div><div class="ac-catalogo-visuais">__ARTE_PRODUTOS_1____ARTE_PRODUTOS_2__</div>
<p class="ac-note">A personalização térmica é operada exclusivamente pela equipe. As peças e técnicas são confirmadas no orçamento.</p>
</div></section>
<section class="ac-section ac-3d-workshop" id="monta-leva-3d"><div class="wrap">
<span class="ac-kicker">NOVA EXPERIÊNCIA · IMPRESSÃO 3D</span>
<h2>CRIAÊ Click Conecta</h2>
<p class="ac-intro">Uma estação de montagem para cada participante criar seu próprio chaveiro modular. Escolha uma base, combine letras e pequenos acessórios, selecione o cordão ou a argola e leve a peça montada. Os componentes são produzidos previamente pela AlphaFest.</p>
<div class="ac-grid">
<article class="ac-card"><div class="ac-3d-visual">__ICON_CLICK_BASE__</div><span class="ac-number">01 · ESCOLHA</span><h3>Base e cores</h3><p>O participante escolhe o modelo de base 3D e as cores disponíveis.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_CLICK_LETRAS__</div><span class="ac-number">02 · PERSONALIZE</span><h3>Letras e detalhes</h3><p>Monte nome curto, iniciais ou uma palavra usando módulos e enfeites do acervo.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_CLICK_CORDAO__</div><span class="ac-number">03 · FINALIZE</span><h3>Cordão ou argola</h3><p>A equipe confere os encaixes, finaliza e entrega o chaveiro personalizado.</p></article>
</div>
<p class="ac-note">Modalidade em desenvolvimento: disponibilidade condicionada à validação de encaixes, resistência, peças pequenas, capacidade de produção e faixa etária. Não indicada para menores de três anos por conter peças pequenas.</p>
<div class="ac-catalogo-visuais single">__ARTE_CLICK__</div>
<a class="btn" href="#orcamento">Solicitar proposta Click Conecta</a>
</div></section>
<section class="ac-section" id="como-funciona"><div class="wrap"><h2>Você imagina. Você cria. Você leva!</h2>
<div class="ac-steps">
<div class="ac-step"><div class="ac-3d-visual ac-3d-step">__ICON_ESCOLHA__</div><b>01</b><h3>Escolha</h3><p>Camiseta, boné, nécessaire, ecobag, caneca ou acessórios da linha 3D.</p></div>
<div class="ac-step"><div class="ac-3d-visual ac-3d-step">__ICON_MONTE__</div><b>02</b><h3>Monte</h3><p>Organize os desenhos da forma que preferir.</p></div>
<div class="ac-step"><div class="ac-3d-visual ac-3d-step">__ICON_PERSONALIZE__</div><b>03</b><h3>Personalize</h3><p>A equipe confere e faz a aplicação em área reservada.</p></div>
<div class="ac-step"><div class="ac-3d-visual ac-3d-step">__ICON_LEVE__</div><b>04</b><h3>Leve</h3><p>Uma lembrança personalizada da sua criação.</p></div></div><div class="ac-catalogo-visuais single">__ARTE_COMO__</div></div></section>
<section class="ac-section white"><div class="wrap ac-show"><div><h2>Seu pequeno mundo, do seu jeito</h2>
<p class="ac-intro">Pets, personagens originais, paisagens, quartos, jardins, brinquedos e muito mais. As coleções são definidas conforme o tema da festa.</p>
<div class="ac-pills"><span class="ac-pill">Pets</span><span class="ac-pill">Casa e móveis</span><span class="ac-pill">Paisagens</span><span class="ac-pill">Personagens</span><span class="ac-pill">Acessórios</span></div></div>
<div>__MASCOTES__</div></div></section>
<section class="ac-section"><div class="wrap"><h2>Para qual ocasião?</h2>
<div class="ac-pills"><span class="ac-pill">Aniversários</span><span class="ac-pill">Casamentos</span><span class="ac-pill">Feiras</span><span class="ac-pill">Escolas</span><span class="ac-pill">Corporativo</span><span class="ac-pill">Confraternizações</span></div>
<p class="ac-note">A estação é acompanhada pela equipe. Crianças não operam a prensa térmica.</p></div></section>
<section class="ac-section white" id="pacotes"><div class="wrap"><h2>Pacotes CRIAÊ Oficinas Personalizadas</h2>
<p class="ac-intro">Escolha seu produto, a quantidade de participantes ou um pacote MIX. A duração, equipe e deslocamento são definidos conforme cada evento.</p>
<div class="ac-grid ac-formats">
<article class="ac-card"><div class="ac-3d-visual">__ICON_FORMATO_PRODUTO__</div><span class="ac-number">POR PRODUTO</span><h3>Uma lembrança para todos</h3><p>Uma opção entre camisetas, bonés, nécessaires, ecobags, canecas de porcelana e canecas de polímero.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_FORMATO_FLEX__</div><span class="ac-number">POR UNIDADE · FLEX</span><h3>Quantidades personalizadas</h3><p>Eventos menores ou quantidades específicas, incluindo 10, 15, 20 e 25 participantes. Sujeito ao mínimo operacional.</p></article>
<article class="ac-card"><div class="ac-3d-visual">__ICON_FORMATO_MIX__</div><span class="ac-number">COMBINAÇÃO · MIX</span><h3>Escolhas diferentes no evento</h3><p>Combine diferentes peças e, após a validação, inclua também o Click Conecta. Quantidades e capacidade são confirmadas previamente.</p></article>
</div><div class="ac-3d-package-note"><strong>CRIAÊ Click Conecta</strong><p>Pacotes exclusivos ou MIX em quantidades Flex, Mini, Fun, Plus e Experience. Valores e disponibilidade sujeitos a protótipos e validação operacional.</p></div><h3 style="margin-top:24px">Sugestões de porte</h3>
<div class="ac-packages">__PACOTES__</div><div class="ac-catalogo-visuais single">__ARTE_PACOTES__</div><p class="ac-note">Valores sob consulta. Pacotes por unidade, MIX e encomendas sem oficina têm cálculo próprio. Antes de fechar, a equipe confirma material, técnica, quantidades, prazo, segurança e capacidade de atendimento.</p></div></section>
<section class="ac-section ac-quote" id="orcamento"><div class="wrap ac-quote-grid"><div>
<h2>Leve o Criaê para seu evento!</h2><p class="ac-intro">Conte para a AlphaFest a ocasião, a quantidade de convidados e o que gostaria de criar. Nossa equipe orienta o melhor formato.</p>
<div class="ac-catalogo-visuais single">__ARTE_CONTATO__</div><a class="btn white" href="__WA__" target="_blank" rel="noopener noreferrer">Conversar pelo WhatsApp</a>
<p class="ac-note">Atendimento a partir de Itatiba/SP. Deslocamento para outras localidades e prazo sujeitos à consulta.</p></div>
<form id="corp-form" class="ac-form">
<label for="criae-evento">Tipo de evento</label><select id="criae-evento" required><option value="">Selecione</option><option>Aniversário</option><option>Casamento</option><option>Feira</option><option>Evento escolar</option><option>Evento corporativo</option><option>Outro evento</option></select>
<label for="corp-item">Pacote</label><select id="corp-item" required><option value="">Selecione</option><option>CRIAÊ Flex - quantidade personalizada</option><option>CRIAÊ Mini - 30 participantes</option><option>CRIAÊ Fun - 50 participantes</option><option>CRIAÊ Plus - 70 participantes</option><option>CRIAÊ Experience - 100 participantes</option><option>CRIAÊ MIX - vários produtos</option><option>CRIAÊ Click Conecta - chaveiros</option><option>CRIAÊ Lembranças - somente encomenda, sem oficina</option></select>
<label for="corp-qtd">Participantes ou unidades aproximadas</label><input id="corp-qtd" type="number" min="1" max="10000" step="1" required>
<label for="criae-peca">Peça de interesse</label><select id="criae-peca"><option value="">A definir</option><option>Camiseta</option><option>Boné</option><option>Nécessaire de algodão</option><option>Ecobag de algodão</option><option>Caneca de porcelana</option><option>Caneca de polímero</option><option>Chaveiro modular 3D</option><option>Combinação de peças (MIX)</option><option>MIX com chaveiros 3D</option></select>
<label for="criae-modalidade">Tipo de criação</label><select id="criae-modalidade"><option value="">A definir</option><option>Peça em branco</option><option>Silhueta pré-estampada</option><option>Cenário pré-estampado</option><option>Montagem de acessórios 3D</option></select>
<label for="criae-cidade">Cidade do evento</label><input id="criae-cidade" maxlength="100" placeholder="Ex.: Itatiba/SP">
<label for="corp-data">Data do evento</label><input id="corp-data" type="date">
<label for="corp-detalhes">Tema, horário, quantidades por produto (se MIX) e detalhes</label><textarea id="corp-detalhes" rows="3" maxlength="1500" placeholder="Conte como imagina a experiência"></textarea>
<button type="submit">Solicitar orçamento do Criaê</button>
<p class="ac-note">Confira os detalhes antes de enviar. Nenhuma compra é feita pelo site.</p>
</form></div></section></main>
<footer class="corp-simple-footer">AlphaFest · Estamos presentes em cada presente!</footer>
__SCRIPT__</body></html>"""
    page = (pagina.replace("__JSON__", structured)
                  .replace("__LOGO__", logo_html)
                  .replace("__HISTORIA__", criae_historia_html(mascote_html))
                  .replace("__CRIAE_CANONICAL__", html.escape(CRIAE_URL, quote=True))
                  .replace("__ICON_LIVRE__", icone_3d("livre", tamanho=92))
                  .replace("__ICON_CONTORNO__", icone_3d("contorno", tamanho=92))
                  .replace("__ICON_CENARIO__", icone_3d("cenario", tamanho=92))
                  .replace("__ICON_ESCOLHA__", icone_3d("escolha", tamanho=84))
                  .replace("__ICON_MONTE__", icone_3d("monte", tamanho=84))
                  .replace("__ICON_PERSONALIZE__", icone_3d("personalize", tamanho=84))
                  .replace("__ICON_LEVE__", icone_3d("leve", tamanho=84))
                  .replace("__MASCOTES__", mascote_html)

                  .replace("__ICON_CAMISETA__", icone_3d("livre", tamanho=84, instancia="item-camiseta"))
                  .replace("__ICON_BONE__", icone_3d("bone", tamanho=84))
                  .replace("__ICON_NECESSAIRE__", icone_3d("necessaire", tamanho=84))
                  .replace("__ICON_ECOBAG__", icone_3d("leve", tamanho=84, instancia="item-ecobag"))
                  .replace("__ICON_PORCELANA__", icone_3d("caneca-porcelana", tamanho=84))
                  .replace("__ICON_POLIMERO__", icone_3d("caneca-polimero", tamanho=84))
                  .replace("__ICON_CLICK_BASE__", icone_3d("chaveiro", tamanho=84))
                  .replace("__ICON_CLICK_LETRAS__", icone_3d("blocos-3d", tamanho=84))
                  .replace("__ICON_CLICK_CORDAO__", icone_3d("cordao", tamanho=84))
                  .replace("__ICON_FORMATO_PRODUTO__", icone_3d("escolha", tamanho=78, instancia="form-produto"))
                  .replace("__ICON_FORMATO_FLEX__", icone_3d("monte", tamanho=78, instancia="form-flex"))
                  .replace("__ICON_FORMATO_MIX__", icone_3d("chaveiro", tamanho=78, instancia="form-mix"))
                  .replace("__ARTE_CAPA__", visuais["capa"])
                  .replace("__ARTE_PRODUTOS_1__", visuais["produtos-1"])
                  .replace("__ARTE_PRODUTOS_2__", visuais["produtos-2"])
                  .replace("__ARTE_CLICK__", visuais["click-conecta"])
                  .replace("__ARTE_COMO__", visuais["como-funciona"])
                  .replace("__ARTE_PACOTES__", visuais["pacotes"])
                  .replace("__ARTE_CONTATO__", visuais["contato"])
                  .replace("__PACOTES__", cards_pacotes)
                  .replace("__WA__", html.escape(wa, quote=True))
                  .replace("__SCRIPT__", quote_form_script(numero, "criae")))
    return _usar_cabecalho_rodape_da_home(page, shell)
