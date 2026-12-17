"""HF288 — trava de segurança antes de publicar Criaê no Worker AlphaFest.

Valida o ZIP *completo* criado pelo Manager, a partir dos dados reais do
Catálogo e da Galeria. Não faz rede nem publica; falha antes do upload.
"""
from __future__ import annotations

from html.parser import HTMLParser
import io
import json
import re
import zipfile
from typing import Any

PAGINAS_OBRIGATORIAS_HF288 = frozenset({
    "index.html",
    "criae/index.html",
    "empresas/index.html",
    "baloes-personalizados/index.html",
    "grafica-rapida/index.html",
    "topos-de-bolo/index.html",
    "papel-de-arroz/index.html",
    "impressao-3d/index.html",
    "sitemap.xml",
    "robots.txt",
    "manifest.webmanifest",
    "sw.js",
    "404.html",
    "STATUS-PRODUCAO.json",
})

CRIAE_TEXTOS_HF288 = (
    "Conheça a história do Criaê",
    "Uma ideia, infinitas histórias.",
    "Silhueta pré-estampada",
    "Cenário pré-estampado",
    "Criaê Experience",
    'id="corp-form"',
    'id="historia"',
    'id="modalidades"',
    'class="ac-3d-icon"',
    'alt="Logotipo oficial Criaê',
    'Thu e Fox',
)


class _LinksEstudioMenu(HTMLParser):
    """Conta somente links reais dentro da navegação principal."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._navs: list[bool] = []
        self.total = 0

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if tag == "nav":
            self._navs.append("site-nav" in (atributos.get("class") or "").split())
        elif tag == "a" and any(self._navs):
            if atributos.get("href") == "/estudio-3d/":
                self.total += 1

    def handle_endtag(self, tag):
        if tag == "nav" and self._navs:
            self._navs.pop()


def validar_pacote_criae_hf288(
    pacote_zip: bytes,
    *,
    total_produtos: int,
    exigir_galeria: bool = True,
    minimo_produtos: int = 1,
) -> dict[str, Any]:
    """Rejeita pacote incompleto antes da publicação do site real."""
    if not isinstance(pacote_zip, bytes) or len(pacote_zip) < 100:
        raise ValueError("O pacote do site está vazio ou inválido.")
    try:
        catalogo = int(total_produtos)
    except (ValueError, TypeError):
        raise ValueError("Não foi possível conferir o total de produtos.") from None
    if catalogo < 1:
        raise ValueError(
            "Publicação bloqueada: o Catálogo retornou zero produtos. "
            "Atualize os dados e prepare novamente a prévia."
        )
    # Limite configurado pela operação, não inferido dos dados do ZIP.
    # Em 11/12/2026 a publicação continha 109 produtos; o Manager exige
    # mínimo de 80 para bloquear snapshots acidentalmente incompletos.
    if catalogo < max(1, int(minimo_produtos)):
        raise ValueError(
            f"Publicação bloqueada: Catálogo com {catalogo} produto(s), "
            f"abaixo do piso de segurança de {minimo_produtos}. "
            "Revise o carregamento e a seleção dos produtos."
        )

    try:
        with zipfile.ZipFile(io.BytesIO(pacote_zip)) as zf:
            nomes = set(zf.namelist())
            faltantes = sorted(PAGINAS_OBRIGATORIAS_HF288 - nomes)
            if faltantes:
                raise ValueError(
                    "Publicação bloqueada: páginas ou arquivos ausentes no ZIP: "
                    + ", ".join(faltantes)
                )
            home = zf.read("index.html").decode("utf-8")
            criae = zf.read("criae/index.html").decode("utf-8")
            sitemap = zf.read("sitemap.xml").decode("utf-8")
            status = json.loads(zf.read("STATUS-PRODUCAO.json"))
    except (zipfile.BadZipFile, UnicodeError, KeyError, json.JSONDecodeError) as exc:
        raise ValueError("Publicação bloqueada: pacote ZIP inválido ou corrompido.") from exc

    if status.get("produtos_snapshot") != catalogo:
        raise ValueError(
            "Publicação bloqueada: o total do Catálogo no ZIP não corresponde "
            "ao total carregado no Manager."
        )
    if 'id="criae-alphafest"' not in home or 'href="/criae/"' not in home:
        raise ValueError(
            "Publicação bloqueada: falta o destaque ou link para Criaê na Home."
        )
    menu_estudio = _LinksEstudioMenu()
    menu_estudio.feed(home)
    menu_estudio.close()
    if menu_estudio.total != 1:
        raise ValueError(
            "Publicação bloqueada: o cabeçalho precisa ter exatamente um link para o Estúdio 3D. "
            "Atualize o Manager e prepare uma nova prévia."
        )
    if exigir_galeria and not re.search(r'galeria|trabalhos realizados', home, re.I):
        raise ValueError(
            "Publicação bloqueada: não foi encontrada a Galeria na Home atual."
        )
    if 'https://alphafest.com.br/criae/' not in sitemap:
        raise ValueError(
            "Publicação bloqueada: a URL Criaê está ausente no sitemap."
        )
    ausentes_criae = [frase for frase in CRIAE_TEXTOS_HF288 if frase not in criae]
    if ausentes_criae:
        raise ValueError(
            "Publicação bloqueada: a página Criaê está incompleta: "
            + ", ".join(ausentes_criae)
        )
    if criae.count('class="ac-3d-icon"') < 10:
        raise ValueError("Publicação bloqueada: faltam ícones explicativos do Criaê.")
    if '<link rel="canonical" href="https://alphafest.com.br/criae/">' not in criae:
        raise ValueError("Publicação bloqueada: canonical do Criaê incorreto.")
    return {
        "ok": True,
        "produtos_snapshot": catalogo,
        "galeria_conferida": bool(exigir_galeria),
        "arquivos_gerados": len(nomes),
        "pagina_criae_bytes": len(criae.encode("utf-8")),
        "sitemap_criae": True,
        "estudio_3d_no_menu": True,
    }
