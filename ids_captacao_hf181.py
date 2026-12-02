"""HF181: impedir edição ambígua de atendimentos com IDs ausentes/repetidos.

Análise apenas em memória, sobre todos os atendimentos, antes dos filtros e
da paginação. Não modifica, reclassifica ou exclui registros.
"""
from __future__ import annotations
from collections import Counter
from collections.abc import Sequence, Mapping
from typing import Any


def validar_ids_captacao_hf181(itens: Sequence[Any] | None) -> dict:
    contagem = Counter()
    for item in itens or ():
        if isinstance(item, Mapping):
            identificador = str(item.get("id") if item.get("id") is not None else "").strip()
            if identificador:
                contagem[identificador] += 1
    repetidos = {chave for chave, quantidade in contagem.items() if quantidade > 1}
    return {"ids_repetidos": repetidos, "ids_unicos": {chave for chave, quantidade in contagem.items() if quantidade == 1}}


def estado_id_captacao_hf181(item: Any, diagnostico: dict | None) -> str:
    if not isinstance(item, Mapping) or not isinstance(diagnostico, dict):
        return "invalido"
    valor = item.get("id")
    identificador = str(valor if valor is not None else "").strip()
    if not identificador:
        return "ausente"
    if identificador in diagnostico.get("ids_repetidos", set()):
        return "repetido"
    if identificador not in diagnostico.get("ids_unicos", set()):
        return "invalido"
    return "seguro"
