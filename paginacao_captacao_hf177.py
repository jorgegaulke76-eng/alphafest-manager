"""HF177 — paginacao somente para a visualizacao da fila de captacao.

A busca, os filtros e a ordem sao aplicados antes da paginacao pela Central.
Nao modifica registros nem torna contatos elegiveis.
"""
from __future__ import annotations
from collections.abc import Sequence
from typing import Any


def pagina_fila_hf177(lista: Sequence[Any] | None, pagina: int = 1,
                      *, tamanho: int = 20) -> dict:
    if lista is None:
        lista = ()
    if type(pagina) is not int or type(tamanho) is not int or not 1 <= tamanho <= 100:
        raise ValueError("Pagina ou limite invalido.")
    total = len(lista)
    paginas = max(1, (total + tamanho - 1) // tamanho)
    atual = min(max(1, pagina), paginas)
    inicio = (atual - 1) * tamanho
    fim = min(total, inicio + tamanho)
    return {
        "registros": list(lista[inicio:fim]),
        "total": total,
        "pagina": atual,
        "paginas": paginas,
        "inicio": inicio,
        "fim": fim,
    }
