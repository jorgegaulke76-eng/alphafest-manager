"""HF274: URLs antigas encontradas no Search Console e ainda acessadas.

Regras 301 para o mecanismo nativo de Static Assets da Cloudflare.
Destinos existentes e de mesma empresa; nenhum produto ou rota nova e inventado.
"""
from __future__ import annotations

from typing import Any

# Manter versoes com e sem barra. Nao incluir rotas que ainda tem pagina real.
REGRAS_LEGADAS_HF274 = (
    ("/quem-somos", "/#quem-somos"),
    ("/quem-somos/", "/#quem-somos"),
    ("/personalizados-copos", "/#categorias"),
    ("/personalizados-copos/", "/#categorias"),
    ("/convites-animados", "/?produto=convite-digital"),
    ("/convites-animados/", "/?produto=convite-digital"),
)


def conteudo_redirecionamentos_hf274() -> str:
    """Retorna sintaxe oficial de redirecionamento Cloudflare Workers Static Assets."""
    linhas = ["# HF274: URLs antigas da AlphaFest (redirecionamento permanente)"]
    for origem, destino in REGRAS_LEGADAS_HF274:
        linhas.append(f"{origem} {destino} 301")
    return "\n".join(linhas) + "\n"


def gravar_redirecionamentos_hf274(arquivo_zip: Any) -> None:
    """Acrescenta o arquivo especial ao pacote sem modificar o trafego."""
    arquivo_zip.writestr("_redirects", conteudo_redirecionamentos_hf274().encode("utf-8"))
