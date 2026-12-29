"""HF113: opcoes de modelos 3D para selecao manual em atendimento real.

Nenhuma escrita, precificacao, correspondencia fuzzy ou cliente automatico.
Ignora nomes duplicados, preservando o campo livre para casos ambiguos.
"""
from __future__ import annotations

from collections import Counter
from catalogo.catalogo_orcamento_service import normalizar_identidade_produto


def opcoes_modelos_3d(catalogo) -> list[str]:
    candidatos = []
    for produto in catalogo or []:
        if not isinstance(produto, dict):
            continue
        if not str(produto.get("biblioteca_3d_id") or "").strip():
            continue
        if produto.get("Ativo") is False:
            continue
        nome = str(produto.get("Nome") or "").strip()
        if nome and normalizar_identidade_produto(nome):
            candidatos.append(nome)
    frequencias = Counter(normalizar_identidade_produto(nome) for nome in candidatos)
    return sorted({
        nome for nome in candidatos
        if frequencias[normalizar_identidade_produto(nome)] == 1
    }, key=str.casefold)
