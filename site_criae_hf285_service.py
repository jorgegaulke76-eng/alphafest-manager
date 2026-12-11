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

CRIAE_URL = "https://alphafest.com.br/criae/"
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
    bloco = """<style id="hf285-criae-home">
#criae-alphafest{padding:34px 20px;background:linear-gradient(115deg,#ebf9ff,#f5f3ff 60%,#fff4f8);color:#153b66}
#criae-alphafest .ac-in{max-width:1160px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:24px;flex-wrap:wrap}
#criae-alphafest strong{font-size:12px;color:#075ab6;letter-spacing:.06em}
#criae-alphafest h2{font-size:clamp(24px,3vw,34px);margin:8px 0;color:#075bb7}
#criae-alphafest p{max-width:700px;line-height:1.6;color:#45627f;margin:0}
#criae-alphafest a{display:inline-flex;align-items:center;min-height:48px;padding:12px 18px;background:#0765be;color:white;text-decoration:none;border-radius:12px;font-weight:800}
#criae-alphafest a:focus-visible{outline:3px solid #ffcf3b;outline-offset:3px}
</style><section id="criae-alphafest" aria-labelledby="ac-home-title"><div class="ac-in">
<div><strong>OFICINAS E EXPERIÊNCIAS PARA EVENTOS</strong><h2 id="ac-home-title">CRIAÊ! Você imagina. Você cria. Você leva!</h2>
<p>Uma atração para aniversários, casamentos, escolas, feiras e empresas. Os convidados montam suas estampas com personagens, pets, cenários e acessórios.</p></div>
<a href="/criae/">Conhecer o Criaê</a></div></section>"""
    pos = page.find('<main class="main" id="produtos">')
    if pos < 0:
        pos = page.find('</main>')
    if pos < 0:
        pos = page.find('</body>')
    if pos >= 0:
        page = page[:pos] + bloco + page[pos:]
    m = re.search(r'(<nav class="site-nav"[^>]*>\s*<div class="site-nav-in"[^>]*>)(.*?)(</div>\s*</nav>)', page, re.S)
    if m and 'href="/criae/"' not in m.group(2):
        page = page[:m.start(3)] + '<a href="/criae/">Criaê · Eventos</a>' + page[m.start(3):]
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
                 + '" alt="Logotipo oficial Criaê - Uma Experiência AlphaFest" width="230" height="230">') if logo else '<div class="ac-title-logo">CRIAÊ<span>Uma Experiência AlphaFest</span></div>'
    mascote_html = ('<img class="ac-mascote" src="' + html.escape(mascotes, quote=True)
                    + '" alt="Thu e Fox, mascotes oficiais AlphaFest" width="460" height="484" loading="lazy">') if mascotes else ''
    cards_pacotes = "".join(
        '<article class="ac-pacote"><span style="background:' + cor + '">CRIAÊ ' + nome +
        '</span><strong>' + str(qtd) + '</strong><small>participantes</small><p>Valor sob consulta</p></article>'
        for nome,qtd,cor in PACOTES
    )
    dados = {"@context":"https://schema.org","@graph":[
        {"@type":"Service","name":"Criaê - Oficinas e Experiências Personalizadas",
         "serviceType":"Oficina de personalização ao vivo em eventos",
         "provider":{"@type":"Organization","name":"AlphaFest","url":"https://alphafest.com.br/"},
         "areaServed":{"@type":"City","name":"Itatiba"},"url":CRIAE_URL},
        {"@type":"BreadcrumbList","itemListElement":[
            {"@type":"ListItem","position":1,"name":"AlphaFest","item":"https://alphafest.com.br/"},
            {"@type":"ListItem","position":2,"name":"Criaê","item":CRIAE_URL}]}
    ]}
    structured = json.dumps(dados, ensure_ascii=False, separators=(",",":")).replace("<","\\u003c")
    pagina = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Criaê: Oficina de Personalização em Eventos em Itatiba | AlphaFest</title>
<meta name="description" content="Criaê AlphaFest: oficinas de personalização ao vivo para aniversários, casamentos, feiras, escolas e eventos corporativos. Cada convidado monta a própria estampa.">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="https://alphafest.com.br/criae/">
<meta name="theme-color" content="#0760b9">
<meta property="og:type" content="website"><meta property="og:locale" content="pt_BR">
<meta property="og:title" content="Criaê - Uma Experiência AlphaFest">
<meta property="og:url" content="https://alphafest.com.br/criae/">
<script type="application/ld+json">__JSON__</script>
<style>
.ac,.ac *{box-sizing:border-box}.ac{font-family:inherit;line-height:1.56;color:#153a62;background:#f4faff}
.ac .wrap{max-width:1120px;margin:auto;padding:0 20px}.ac h1,.ac h2,.ac h3{line-height:1.15}
.ac h2{font-size:clamp(24px,3.3vw,34px);color:#075b9f;margin:0 0 16px}
.ac h3{font-size:18px;color:#075b9f;margin:0 0 8px}.ac p{line-height:1.62}
.ac .ac-hero{background:linear-gradient(118deg,#0658ad,#03acd9);color:#fff;padding:38px 0 48px}
.ac .ac-hero .wrap{display:grid;grid-template-columns:1fr 270px;gap:25px;align-items:center}
.ac .ac-hero h1{color:white;font-size:clamp(31px,5vw,52px);margin:10px 0 18px}
.ac .ac-hero p{color:#ecfaff;font-size:18px;max-width:700px}
.ac .ac-kicker{font-weight:900;color:#ffe364;letter-spacing:.065em;font-size:13px}
.ac .ac-logo{width:100%;height:auto;filter:drop-shadow(0 10px 17px #003c7970)}
.ac .ac-title-logo{font-weight:1000;font-size:46px;color:white;text-shadow:0 5px 0 #053d7e;text-align:center}
.ac .ac-title-logo span{display:block;font-size:15px;text-shadow:none;margin-top:8px}
.ac .btn{display:inline-flex;align-items:center;justify-content:center;min-height:46px;border-radius:11px;background:#ffdc4f;color:#143c71!important;padding:11px 19px;font-weight:900;text-decoration:none!important}
.ac .btn.white{background:#fff;color:#075ca6!important}.ac a:focus-visible,.ac button:focus-visible{outline:3px solid #f5c72d;outline-offset:3px}
.ac .ac-section{padding:53px 0}.ac .ac-section.white{background:#fff}.ac .ac-intro{font-size:16px;color:#496987;max-width:830px;margin:0 0 23px}
.ac .ac-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.ac .ac-card{background:white;border:1px solid #d9e7f6;border-radius:16px;padding:22px;min-width:0;box-shadow:0 9px 22px #1355910c}
.ac .ac-icon{font-size:31px;margin:0 0 12px}.ac .ac-card p{font-size:15px;margin:0;color:#496782}
.ac .ac-steps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px}
.ac .ac-step{background:#eaf7ff;border-radius:14px;padding:18px}.ac .ac-step b{color:#0756af;font-size:23px}
.ac .ac-step p{margin:0;font-size:14px;color:#4a6680}
.ac .ac-pills{display:flex;flex-wrap:wrap;gap:10px}.ac .ac-pill{border-radius:30px;background:#e7f5ff;padding:10px 16px;color:#0754a4;font-weight:800}
.ac .ac-packages{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.ac .ac-pacote{display:flex;flex-direction:column;align-items:center;background:white;border:1px solid #d8e8fa;border-radius:15px;padding:20px;text-align:center}
.ac .ac-pacote span{color:#19395f;font-size:13px;font-weight:900;padding:9px 12px;border-radius:9px}
.ac .ac-pacote strong{color:#075ab2;font-size:46px;margin:12px 0 2px}.ac .ac-pacote small{color:#4e6985}.ac .ac-pacote p{color:#4b6782;font-size:13px}
.ac .ac-show{display:grid;grid-template-columns:1fr 290px;gap:20px;align-items:center}.ac .ac-mascote{display:block;width:100%;height:auto}
.ac .ac-note{color:#56728d;font-size:13px;margin-top:20px}.ac .ac-quote{background:linear-gradient(120deg,#e8f6ff,#fff1fa)}
.ac .ac-quote-grid{display:grid;grid-template-columns:1fr 1fr;gap:26px;align-items:start}
.ac .ac-form{display:grid;gap:9px;background:white;border:1px solid #d5e8f7;border-radius:18px;padding:24px}
.ac .ac-form label{color:#0b568f;font-weight:800;font-size:14px;margin-top:7px}
.ac .ac-form select,.ac .ac-form input,.ac .ac-form textarea{width:100%;min-height:44px;border:1px solid #acc7de;border-radius:10px;padding:11px;font:inherit;background:#fff;color:#15385d}
.ac .ac-form button{background:#0866b7;color:#fff;border:0;padding:13px;border-radius:11px;font-weight:900;cursor:pointer;margin-top:8px}
@media(max-width:850px){.ac .ac-hero .wrap,.ac .ac-show,.ac .ac-quote-grid{grid-template-columns:1fr}.ac .ac-logo{max-width:230px}.ac .ac-grid{grid-template-columns:repeat(2,1fr)}.ac .ac-steps,.ac .ac-packages{grid-template-columns:repeat(2,1fr)}}
@media(max-width:520px){.ac .ac-grid,.ac .ac-steps,.ac .ac-packages{grid-template-columns:1fr}.ac .ac-section{padding:35px 0}.ac .ac-hero p{font-size:16px}}
</style></head><body><header class="corp-hero"></header><main class="ac">
<section class="ac-hero"><div class="wrap">
<div><div class="ac-kicker">OFICINAS & EXPERIÊNCIAS PERSONALIZADAS · ALPHAFEST</div>
<h1>CRIAÊ! A personalização vira atração da festa.</h1>
<p>Em aniversários, casamentos, feiras, escolas e eventos corporativos, cada convidado escolhe desenhos, monta a composição e leva uma lembrança exclusiva.</p>
<a class="btn" href="#orcamento">Levar o Criaê para meu evento</a></div>
<div>__LOGO__</div></div></section>
<section class="ac-section white" id="modalidades"><div class="wrap">
<h2>Três maneiras de criar</h2><p class="ac-intro">As coleções e os elementos são combinados com quem contrata. Cada convidado escolhe onde posicionar os desenhos.</p>
<div class="ac-grid">
<article class="ac-card"><div class="ac-icon" aria-hidden="true">✏️</div><h3>Peça em branco</h3><p>Uma base livre para escolher pets, personagens, objetos e acessórios e montar do zero.</p></article>
<article class="ac-card"><div class="ac-icon" aria-hidden="true">🖼️</div><h3>Silhueta pré-estampada</h3><p>O contorno já aparece na peça e o participante preenche ou complementa a cena.</p></article>
<article class="ac-card"><div class="ac-icon" aria-hidden="true">🏡</div><h3>Cenário pré-estampado</h3><p>Casa, quarto, floresta ou paisagem recebem personagens e elementos escolhidos na hora.</p></article>
</div></div></section>
<section class="ac-section" id="como-funciona"><div class="wrap"><h2>Você imagina. Você cria. Você leva!</h2>
<div class="ac-steps">
<div class="ac-step"><b>01</b><h3>Escolha</h3><p>Camiseta, ecobag ou outro item compatível com o evento.</p></div>
<div class="ac-step"><b>02</b><h3>Monte</h3><p>Organize os desenhos da forma que preferir.</p></div>
<div class="ac-step"><b>03</b><h3>Personalize</h3><p>A equipe confere e faz a aplicação em área reservada.</p></div>
<div class="ac-step"><b>04</b><h3>Leve</h3><p>Uma lembrança personalizada da sua criação.</p></div></div></div></section>
<section class="ac-section white"><div class="wrap ac-show"><div><h2>Seu pequeno mundo, do seu jeito</h2>
<p class="ac-intro">Pets, personagens originais, paisagens, quartos, jardins, brinquedos e muito mais. As coleções são definidas conforme o tema da festa.</p>
<div class="ac-pills"><span class="ac-pill">🐶 Pets</span><span class="ac-pill">🏡 Casa e móveis</span><span class="ac-pill">🌳 Paisagens</span><span class="ac-pill">🧒 Personagens</span><span class="ac-pill">🌸 Acessórios</span></div></div>
<div>__MASCOTES__</div></div></section>
<section class="ac-section"><div class="wrap"><h2>Para qual ocasião?</h2>
<div class="ac-pills"><span class="ac-pill">Aniversários</span><span class="ac-pill">Casamentos</span><span class="ac-pill">Feiras</span><span class="ac-pill">Escolas</span><span class="ac-pill">Corporativo</span><span class="ac-pill">Confraternizações</span></div>
<p class="ac-note">A estação é acompanhada pela equipe. Crianças não operam a prensa térmica.</p></div></section>
<section class="ac-section white" id="pacotes"><div class="wrap"><h2>Pacotes Criaê</h2>
<p class="ac-intro">Quatro portes de experiência. Peças, duração, equipe e deslocamento são definidos conforme a proposta do evento.</p>
<div class="ac-packages">__PACOTES__</div><p class="ac-note">Valores, disponibilidade e possibilidades de personalização são confirmados no orçamento. Os preços de planejamento não estão publicados nesta página.</p></div></section>
<section class="ac-section ac-quote" id="orcamento"><div class="wrap ac-quote-grid"><div>
<h2>Leve o Criaê para seu evento!</h2><p class="ac-intro">Conte para a AlphaFest a ocasião, a quantidade de convidados e o que gostaria de criar. Nossa equipe orienta o melhor formato.</p>
<a class="btn white" href="__WA__" target="_blank" rel="noopener noreferrer">Conversar pelo WhatsApp</a>
<p class="ac-note">Atendimento a partir de Itatiba/SP. Deslocamento para outras localidades e prazo sujeitos à consulta.</p></div>
<form id="corp-form" class="ac-form">
<label for="criae-evento">Tipo de evento</label><select id="criae-evento" required><option value="">Selecione</option><option>Aniversário</option><option>Casamento</option><option>Feira</option><option>Evento escolar</option><option>Evento corporativo</option><option>Outro evento</option></select>
<label for="corp-item">Pacote</label><select id="corp-item" required><option value="">Selecione</option><option>Criaê Mini - 30 participantes</option><option>Criaê Fun - 50 participantes</option><option>Criaê Plus - 70 participantes</option><option>Criaê Experience - 100 participantes</option><option>Outro número de participantes</option></select>
<label for="corp-qtd">Participantes aproximados</label><input id="corp-qtd" type="number" min="1" max="10000" step="1" required>
<label for="criae-peca">Peça de interesse</label><select id="criae-peca"><option value="">A definir</option><option>Camiseta</option><option>Ecobag</option><option>Boné</option><option>Nécessaire</option><option>Caneca</option><option>Combinação de peças</option></select>
<label for="criae-modalidade">Tipo de criação</label><select id="criae-modalidade"><option value="">A definir</option><option>Peça em branco</option><option>Silhueta pré-estampada</option><option>Cenário pré-estampado</option></select>
<label for="criae-cidade">Cidade do evento</label><input id="criae-cidade" maxlength="100" placeholder="Ex.: Itatiba/SP">
<label for="corp-data">Data do evento</label><input id="corp-data" type="date">
<label for="corp-detalhes">Tema, horário e detalhes</label><textarea id="corp-detalhes" rows="3" maxlength="1500" placeholder="Conte como imagina a experiência"></textarea>
<button type="submit">Solicitar orçamento do Criaê</button>
<p class="ac-note">Confira os detalhes antes de enviar. Nenhuma compra é feita pelo site.</p>
</form></div></section></main>
<footer class="corp-simple-footer">AlphaFest · Estamos presentes em cada presente!</footer>
__SCRIPT__</body></html>"""
    page = (pagina.replace("__JSON__", structured)
                  .replace("__LOGO__", logo_html)
                  .replace("__MASCOTES__", mascote_html)
                  .replace("__PACOTES__", cards_pacotes)
                  .replace("__WA__", html.escape(wa, quote=True))
                  .replace("__SCRIPT__", quote_form_script(numero, "criae")))
    return _usar_cabecalho_rodape_da_home(page, shell)
