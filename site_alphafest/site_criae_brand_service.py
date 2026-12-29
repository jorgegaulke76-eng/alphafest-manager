"""Conteúdo e identidade portável do Criaê, hoje uma experiência AlphaFest.

Centraliza texto e metadados próprios para que a futura independência do Criaê
não exija reescrever a história ou misturá-la ao catálogo da AlphaFest.
A mudança de domínio deve ser configurada e testada explicitamente no futuro.
"""
from __future__ import annotations

from dataclasses import dataclass
from html import escape

from site_alphafest.site_criae_3d_icons import icone_3d


@dataclass(frozen=True)
class CriaeBrand:
    nome: str = "CRIAÊ Oficinas Personalizadas"
    assinatura: str = "Uma Experiência AlphaFest"
    slogan: str = "Você imagina. Você cria. Você leva!"
    origem_atual: str = "https://alphafest.com.br"
    rota_atual: str = "/criae/"

    @property
    def url_atual(self) -> str:
        return self.origem_atual.rstrip("/") + self.rota_atual


CRIAE_BRAND = CriaeBrand()

HISTORIA = {
    "chamada": "Conheça a história do Criaê",
    "titulo": "Uma ideia, infinitas histórias.",
    "pergunta": "E se, em vez de apenas ganhar uma lembrancinha, cada pessoa pudesse criar a sua própria história?",
    "paragrafos": (
        "Foi dessa ideia que surgiu o Criaê — Uma Experiência AlphaFest: "
        "um espaço onde a imaginação ganha vida e cada escolha torna uma peça especial.",
        "Uma camiseta pode virar um mundo encantado. Uma ecobag pode se "
        "transformar em um jardim com flores, personagens e pets. "
        "Cada convidado escolhe, combina e monta a composição do seu jeito.",
        "Nossa equipe cuida da aplicação. Assim, cada pessoa leva uma lembrança "
        "que guarda mais do que uma estampa: guarda o momento de ter criado algo seu.",
    ),
    "frase": "No Criaê, você não leva apenas uma lembrança. Você leva uma história que ajudou a criar.",
    "etapas": (
        ("Imagine", "Escolha os elementos, o cenário e o que deseja contar.", "livre"),
        ("Crie", "Combine personagens, pets, cores e acessórios do seu jeito.", "monte"),
        ("Leve", "Nossa equipe finaliza a peça para guardar esse momento.", "leve"),
    ),
}


def criae_historia_html(mascotes_html: str) -> str:
    """Seção da história; usa imagem dos mascotes oficiais, jamais redesenha seus rostos."""
    cards = "".join(
        '<article class="ac-story-card"><div class="ac-story-icon">'
        + icone_3d(icone, tamanho=72, instancia="historia-" + icone)
        + '</div><h3>' + escape(titulo) + '</h3><p>' + escape(texto) + '</p></article>'
        for titulo, texto, icone in HISTORIA["etapas"]
    )
    paragrafos = "".join("<p>" + escape(texto) + "</p>" for texto in HISTORIA["paragrafos"])
    imagem = ('<div class="ac-story-mascots">' + mascotes_html + '</div>') if mascotes_html else ''
    return (
        '<section class="ac-section ac-story" id="historia" aria-labelledby="ac-historia-titulo">'
        '<div class="wrap"><div class="ac-story-layout"><div class="ac-story-copy">'
        '<span class="ac-kicker">' + escape(HISTORIA["chamada"]) + '</span>'
        '<h2 id="ac-historia-titulo">' + escape(HISTORIA["titulo"]) + '</h2>'
        '<p class="ac-story-question">' + escape(HISTORIA["pergunta"]) + '</p>'
        + paragrafos
        + '<blockquote class="ac-story-quote">' + escape(HISTORIA["frase"]) + '</blockquote>'
        + '<p class="ac-story-signature">' + escape(CRIAE_BRAND.slogan) + '</p>'
        + '</div><aside class="ac-story-visual" aria-label="Mascotes oficiais Thu e Fox da AlphaFest">'
        + imagem
        + '<span class="ac-story-visual-caption">Thu e Fox dão as boas-vindas à imaginação.</span>'
        + '</aside></div><div class="ac-story-cards">' + cards + '</div></div></section>'
    )
