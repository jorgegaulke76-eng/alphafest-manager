"""HF280: prévia da página Gráfica Rápida dentro da Central do Site.

Somente renderiza HTML local com o catálogo que o Manager já possui.
Não lê banco, não transmite dados, não publica e não altera DNS.
"""
from __future__ import annotations

from typing import Any, Callable

from site_alphafest.site_grafica_hf278_service import grafica_page
from site_alphafest.site_especialidades_hf283_service import ESPECIALIDADES_HF283, especialidade_page
from site_alphafest.site_criae_hf285_service import criae_page


def gerar_preview_grafica_hf280(
    html_home: str,
    catalogo: Any,
    empresa: Any,
    *,
    imagem_resolver: Callable[[str], str] | None = None,
) -> str:
    """Usa exatamente o mesmo gerador e a mesma seleção de produtos da produção."""
    if not isinstance(html_home, str) or not html_home.strip():
        return ""
    dados = empresa if isinstance(empresa, dict) else {}
    telefone = str(dados.get("whatsapp_catalogo") or dados.get("celular") or "").strip()
    pagina = grafica_page(
        telefone,
        html_home,
        produtos=catalogo,
        imagem_resolver=imagem_resolver,
    )
    aviso = (
        '<div role="status" class="afg-preview-only" '
        'style="position:relative;z-index:1000;padding:10px 18px;'
        'background:#075a9c;color:#fff;text-align:center;font-weight:700">'
        'PRÉVIA INTERNA · GRÁFICA RÁPIDA · NÃO PUBLICADA</div>'
    )
    return pagina.replace("<body>", "<body>" + aviso, 1)


def gerar_preview_especialidade_hf283(
    html_home: str, catalogo: Any, empresa: Any, slug: str, *,
    imagem_resolver: Callable[[str], str] | None = None,
) -> str:
    """Exibe a mesma página de produção sem modificar catálogo ou publicar."""
    if slug not in ESPECIALIDADES_HF283:
        raise ValueError("Especialidade desconhecida na prévia.")
    if not isinstance(html_home, str) or not html_home.strip():
        return ""
    dados = empresa if isinstance(empresa, dict) else {}
    telefone = str(dados.get("whatsapp_catalogo") or dados.get("celular") or "").strip()
    page = especialidade_page(slug, telefone, html_home,
                              produtos=catalogo, imagem_resolver=imagem_resolver)
    aviso = (
        '<div role="status" class="afsp-preview-only" '
        'style="position:relative;z-index:1000;padding:10px 18px;'
        'background:#075a9c;color:#fff;text-align:center;font-weight:700">'
        'PRÉVIA INTERNA · ' + ESPECIALIDADES_HF283[slug]["label"].upper()
        + ' · NÃO PUBLICADA</div>'
    )
    return page.replace("<body>", "<body>" + aviso, 1)


def gerar_preview_criae_hf288(html_home: str, empresa: Any) -> str:
    """A mesma página Criaê do pacote público, com aviso de prévia visível.

    Reutiliza cabeçalho, menu, logos e rodapé originais da AlphaFest.
    """
    if not isinstance(html_home, str) or not html_home.strip():
        return ""
    dados = empresa if isinstance(empresa, dict) else {}
    telefone = str(dados.get("whatsapp_catalogo") or dados.get("celular") or "").strip()
    pagina = criae_page(telefone, html_home)
    aviso = (
        '<div role="status" class="ac-preview-only" '
        'style="position:relative;z-index:1000;padding:10px 18px;'
        'background:#075a9c;color:#fff;text-align:center;font-weight:700">'
        'PRÉVIA INTERNA · CRIAÊ · NÃO PUBLICADA</div>'
    )
    return pagina.replace("<body>", "<body>" + aviso, 1)
