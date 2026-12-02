"""HF182: resumo somente leitura das pendências de IDs na captação.

Não cria IDs, não altera os atendimentos e não expõe dados pessoais no resumo.
"""
from __future__ import annotations
from collections.abc import Mapping, Sequence
from typing import Any

from ids_captacao_hf181 import validar_ids_captacao_hf181, estado_id_captacao_hf181


def resumo_ids_captacao_hf182(
    itens: Sequence[Any] | None,
    diagnostico: dict | None = None,
) -> dict[str, int]:
    """Conta registros (não apenas IDs distintos) em toda a base."""
    registros = itens if itens is not None else ()
    base = diagnostico if diagnostico is not None else validar_ids_captacao_hf181(registros)
    total = {"repetidos": 0, "ausentes": 0, "invalidos": 0, "seguros": 0}
    for item in registros:
        estado = estado_id_captacao_hf181(item, base)
        chave = {"repetido": "repetidos", "ausente": "ausentes",
                 "invalido": "invalidos", "seguro": "seguros"}[estado]
        total[chave] += 1
    total["pendentes"] = total["repetidos"] + total["ausentes"] + total["invalidos"]
    total["total"] = total["pendentes"] + total["seguros"]
    return total
