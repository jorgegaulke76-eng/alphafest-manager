"""HF147: sincroniza pagina da consulta quando categoria/busca mudam.

Puro e sem acesso a banco ou sessao Streamlit.
"""
from __future__ import annotations


def ajustar_pagina_consulta(pagina_atual, contexto_anterior, contexto_atual, total_paginas):
    """Retorna pagina valida e evita manter pagina de outra consulta."""
    try:
        total = max(1, int(total_paginas))
    except (ValueError, TypeError, OverflowError):
        total = 1
    if contexto_anterior != contexto_atual:
        return 1
    try:
        pagina = int(pagina_atual)
    except (ValueError, TypeError, OverflowError):
        return 1
    return max(1, min(pagina, total))
