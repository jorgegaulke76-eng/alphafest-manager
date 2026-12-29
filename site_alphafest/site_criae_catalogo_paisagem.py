"""Painéis responsivos do catálogo CRIAÊ, com recortes de apresentação das artes aprovadas.

Os WebP originais permanecem intactos. O CSS mostra somente as ilustrações
de cada produto, na proporção de origem; os textos permanecem selecionáveis.
"""
from __future__ import annotations
from html import escape

# Todos os sete pôsteres do catálogo têm 720 x 1018 pixels.
_ART_W, _ART_H = 720, 1018

def _recorte(x: int, y: int, w: int, h: int) -> str:
    if not (0 <= x < _ART_W and 0 <= y < _ART_H and 0 < w <= _ART_W-x and 0 < h <= _ART_H-y):
        raise ValueError("Recorte fora dos limites da arte oficial")
    # Uma única escala para os dois eixos; nenhum estiramento da ilustração.
    px = x / (_ART_W-w) * 100 if w < _ART_W else 0
    py = y / (_ART_H-h) * 100 if h < _ART_H else 0
    return (f'<div class="ac-art-crop" aria-hidden="true" style="aspect-ratio:{w}/{h};'
            f'background-size:{_ART_W/w*100:.5f}% {_ART_H/h*100:.5f}%;'
            f'background-position:{px:.5f}% {py:.5f}%"></div>')

def _item(nome: str, texto: str, recorte: tuple[int, int, int, int], cor: str) -> str:
    return ('<div class="ac-art-item" style="--ac-item-color:'+cor+'">'
            +_recorte(*recorte)+'<div class="ac-art-item-copy"><h3>'+escape(nome)
            +'</h3><p>'+escape(texto)+'</p></div></div>')

def _grade(itens: tuple, colunas: int = 3) -> str:
    return f'<div class="ac-art-grid ac-art-grid-{colunas}">' + "".join(_item(*i) for i in itens) + '</div>'

def _marca() -> str:
    return '<span class="ac-art-logo" role="img" aria-label="Logotipo original CRIAÊ"></span>'

def _mascotes() -> str:
    return '<div class="ac-art-mascotes" role="img" aria-label="Thu e Fox, mascotes oficiais AlphaFest"></div>'

def _nota(texto: str) -> str:
    return '<p class="ac-art-note">'+escape(texto)+'</p>'

def _figura(chave: str, titulo: str, subtitulo: str, conteudo: str, arte: str = "", nota: str = "") -> str:
    estilo = ' style="--ac-art:url(\'' + escape(arte, quote=True) + '\')"' if arte else ''
    return (
        '<figure class="ac-catalogo-fig ac-art-paisagem" data-catalogo="'+escape(chave)+'"'+estilo+'>'
        '<div class="ac-art-heading">'+_marca()+'<div><h3>'+escape(titulo)+'</h3>'
        '<p>'+escape(subtitulo)+'</p></div></div>'+conteudo+(_nota(nota) if nota else '')+'</figure>'
    )

_PRODUTOS_1 = (
    ("Camisetas", "Modelos e tamanhos definidos para a proposta do evento.", (35,416,240,140), "#df197c"),
    ("Bonés", "Personalização em área adequada ao modelo escolhido.", (35,574,240,140), "#078bda"),
    ("Nécessaires", "Lembrança prática e charmosa, no mesmo estilo da ecobag.", (35,731,240,140), "#e4a400"),
)
_PRODUTOS_2 = (
    ("Ecobags", "Sacolas de algodão com ótimo espaço para personalização.", (302,462,134,121), "#62b700"),
    ("Canecas de porcelana", "Peças clássicas para experiências especiais.", (302,601,134,118), "#df197c"),
    ("Canecas de polímero", "Opção leve e resistente, ideal para propostas específicas.", (302,736,134,122), "#8134c9"),
)
_ETAPAS = (
    ("1. Escolha a peça", "Camiseta, boné, nécessaire, ecobag, caneca ou Click Conecta.", (35,414,174,140), "#df197c"),
    ("2. Personalize", "O participante escolhe tema, cores e elementos da sua criação.", (386,415,153,135), "#078bda"),
    ("3. Produção assistida", "A equipe AlphaFest orienta e finaliza cada etapa com segurança.", (38,634,175,132), "#35a300"),
    ("4. Leve a experiência", "Cada participante sai com sua lembrança pronta.", (392,635,151,132), "#ec8700"),
)
_CLICK = (
    ("1. Escolha a base", "Selecione formato, cor e estilo do chaveiro.", (30,643,197,151), "#df197c"),
    ("2. Monte as letras", "Crie nome curto, iniciais ou combinações com enfeites.", (265,647,193,148), "#078bda"),
    ("3. Finalize", "Escolha cordão, argola ou acessório para levar pronto.", (482,623,216,174), "#35a300"),
)
_PACOTES = (
    ("Por produto", "Uma peça escolhida para todos os participantes.", (287,394,73,59), "#df197c"),
    ("Flex", "Quantidades personalizadas para eventos menores.", (287,469,73,59), "#078bda"),
    ("Mini", "30 participantes.", (295,542,69,42), "#e4a400"),
    ("Fun", "50 participantes.", (295,600,69,42), "#35a300"),
    ("Plus", "70 participantes.", (295,657,69,42), "#8134c9"),
    ("Experience", "100 participantes.", (295,714,69,42), "#ec8700"),
    ("MIX", "Combinação de produtos na mesma proposta.", (295,776,69,59), "#078bda"),
)

def catalogo_paisagem(chave: str, arte: str) -> str:
    """Reorganiza a apresentação de cada arte sem alterar o arquivo original."""
    if not arte:
        return ""
    if chave == "capa":
        return _figura(chave, "CRIAÊ Oficinas Personalizadas", "Uma experiência AlphaFest",
            '<div class="ac-art-split"><div class="ac-art-copy">'
            '<h4>Você imagina. Você cria. Você leva!</h4>'
            '<p>Oficinas criativas para festas, eventos, escolas e ações corporativas.</p>'
            '<div class="ac-art-tags"><span>Camisetas</span><span>Bonés</span><span>Nécessaires</span><span>Ecobags</span><span>Canecas</span><span>Click Conecta</span></div>'
            '</div>'+_mascotes()+'</div>')
    if chave == "produtos-1":
        return _figura(chave, "Produtos da oficina", "Peças personalizadas para criar e levar.", _grade(_PRODUTOS_1), arte,
            "Todas as peças são definidas conforme o perfil do evento e a disponibilidade de materiais.")
    if chave == "produtos-2":
        return _figura(chave, "Mais opções para personalizar", "Variedade para diferentes tipos de evento.", _grade(_PRODUTOS_2), arte,
            "A técnica de personalização é definida conforme o item, o evento e a segurança da oficina.")
    if chave == "como-funciona":
        return _figura(chave, "Como funciona", "Uma oficina criativa, prática e divertida.", _grade(_ETAPAS, 4), arte,
            "Ideal para festas, escolas, empresas, aniversários, ações promocionais, datas especiais e oficinas em grupo.")
    if chave == "click-conecta":
        return _figura(chave, "CRIAÊ Click Conecta", "Uma oficina de chaveiros modulares em 3D.", _grade(_CLICK), arte,
            "Cada participante monta sua própria peça de forma divertida e criativa. Disponibilidade sujeita à validação dos modelos e da faixa etária do evento.")
    if chave == "pacotes":
        return _figura(chave, "Formatos e pacotes", "Modelos flexíveis para diferentes tamanhos de evento.", _grade(_PACOTES, 4), arte,
            "Valores sob consulta. A equipe confirma materiais, quantidades e formato ideal para cada evento.")
    if chave == "contato":
        return _figura(chave, "Vamos criar juntos?", "Solicite uma proposta para o seu evento.",
            '<div class="ac-art-split"><div class="ac-art-copy"><h4>CRIAÊ Oficinas Personalizadas</h4>'
            '<p>Uma experiência AlphaFest. Você imagina. Você cria. Você leva!</p>'
            '<p><a href="https://www.instagram.com/criaeoficinaspersonalizadas/" target="_blank" rel="noopener noreferrer">@criaeoficinaspersonalizadas</a></p>'
            '<p><a href="https://alphafest.com.br/criae/">alphafest.com.br/criae/</a></p>'
            '</div>'+_mascotes()+'</div>', nota="Catálogo sujeito a atualização. Valores sob consulta.")
    raise ValueError("Página do catálogo desconhecida: "+chave)

def catalogo_css(logo: str, mascotes: str) -> str:
    """Reutiliza os arquivos oficiais uma única vez em todos os painéis."""
    return """
.ac{--ac-art-logo:url('__LOGO__');--ac-art-mascotes:url('__MASCOTES__')}
.ac .ac-catalogo-visuais,.ac .ac-catalogo-visuais.single{display:grid;grid-template-columns:minmax(0,1fr);gap:18px;max-width:none;margin:20px 0 7px;width:100%}
.ac .ac-art-paisagem{position:relative;display:grid;gap:16px;margin:0;padding:20px;background:linear-gradient(145deg,#e4f6ff 0%,#fdfefe 43%,#f3f9ff 100%);border:1px solid #d4e8f7;border-radius:16px;overflow:hidden;min-width:0;box-shadow:0 4px 14px #0b4d8110}
.ac .ac-art-heading{display:grid;grid-template-columns:104px minmax(0,1fr);align-items:center;gap:14px}
.ac .ac-art-logo{display:block;width:100%;aspect-ratio:1;background-image:var(--ac-art-logo);background-repeat:no-repeat;background-position:center;background-size:contain}
.ac .ac-art-heading h3{font-size:clamp(21px,3vw,30px);color:#08478d;line-height:1.15;margin:0 0 6px;font-weight:800}
.ac .ac-art-heading p{font-size:16px;margin:0;color:#315e7c;line-height:1.4}
.ac .ac-art-grid{display:grid;gap:13px;grid-template-columns:repeat(3,minmax(0,1fr))}
.ac .ac-art-grid-4{grid-template-columns:repeat(4,minmax(0,1fr))}
.ac .ac-art-item{display:flex;flex-direction:column;align-items:center;gap:10px;min-width:0;padding:14px 12px;background:#fff;border:1px solid #dceaf7;border-top:3px solid var(--ac-item-color);border-radius:12px;text-align:center}
.ac .ac-art-crop{width:100%;max-width:190px;background-image:var(--ac-art);background-repeat:no-repeat;border-radius:8px;flex-shrink:0}
.ac .ac-art-grid-4 .ac-art-crop{max-width:124px}
.ac [data-catalogo="produtos-2"] .ac-art-crop{max-width:132px}
.ac .ac-art-item-copy{min-width:0}
.ac .ac-art-item h3{font-size:17px;color:#075a9c;margin:0 0 5px;line-height:1.2}
.ac .ac-art-item p{font-size:15px;color:#456179;margin:0;line-height:1.42;overflow-wrap:anywhere}
.ac .ac-art-note{border-left:4px solid #ffcb39;border-radius:5px;background:#fff9df;padding:10px 13px;font-size:14px;line-height:1.45;color:#435b74;margin:0}
.ac .ac-art-split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,235px);align-items:center;gap:20px}
.ac .ac-art-copy{min-width:0}
.ac .ac-art-copy h4{font-size:clamp(20px,2.6vw,30px);line-height:1.2;color:#075a9c;margin:0 0 10px}
.ac .ac-art-copy p{font-size:16px;line-height:1.5;margin:0 0 10px;overflow-wrap:anywhere}
.ac .ac-art-mascotes{width:100%;aspect-ratio:460/484;background-image:var(--ac-art-mascotes);background-size:contain;background-repeat:no-repeat;background-position:center}
.ac .ac-art-tags{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.ac .ac-art-tags span{display:inline-block;border:1px solid #d4e8f7;border-radius:7px;background:#fff;color:#075a9c;font-weight:700;font-size:14px;padding:6px 10px}
.ac [data-catalogo="pacotes"] .ac-art-item{flex-direction:row;align-items:center;text-align:left;padding:10px;gap:8px}
.ac [data-catalogo="pacotes"] .ac-art-crop{width:40px;max-width:40px}
.ac [data-catalogo="pacotes"] .ac-art-item h3{font-size:16px}
.ac [data-catalogo="pacotes"] .ac-art-item p{font-size:14px}
@media(max-width:780px){
 .ac .ac-art-paisagem{padding:14px;gap:12px}
 .ac .ac-art-heading{grid-template-columns:78px minmax(0,1fr);gap:10px}
 .ac .ac-art-heading p{font-size:14px}
 .ac .ac-art-grid,.ac .ac-art-grid-4{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
 .ac .ac-art-split{grid-template-columns:minmax(0,1fr) minmax(0,135px);gap:12px}
}
@media(max-width:520px){
 .ac .ac-art-heading{grid-template-columns:66px minmax(0,1fr)}
 .ac .ac-art-heading h3{font-size:20px}
 .ac .ac-art-grid,.ac .ac-art-grid-4{grid-template-columns:minmax(0,1fr)}
 .ac .ac-art-item{flex-direction:row;text-align:left;gap:12px;padding:11px;align-items:center}
 .ac .ac-art-crop,.ac .ac-art-grid-4 .ac-art-crop{width:94px;max-width:30%}
 .ac .ac-art-split{grid-template-columns:minmax(0,1fr) minmax(0,92px)}
 .ac .ac-art-note{font-size:14px}
 .ac .ac-art-copy h4{font-size:21px}
 .ac .ac-art-tags span{font-size:13px}
}
""".replace("__LOGO__", logo).replace("__MASCOTES__", mascotes)
