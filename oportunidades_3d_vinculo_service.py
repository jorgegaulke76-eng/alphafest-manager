"""HF112: vinculo SOMENTE DE LEITURA entre interesse real e catalogo 3D.

Nao gera contato, proposta, venda ou vinculo persistido. Apenas correspondencia
EXATA por nome oficial ou alias, rejeitando nomes ambiguos.
"""
from __future__ import annotations

from catalogo.catalogo_orcamento_service import aliases_catalogo_atomicos, normalizar_identidade_produto


def encontrar_produto_3d_exato(interesse: str, catalogo) -> dict | None:
    chave = normalizar_identidade_produto(interesse)
    if not chave:
        return None
    candidatos = []
    ids = set()
    for item in (catalogo or []):
        if not isinstance(item, dict):
            continue
        if not str(item.get("biblioteca_3d_id") or "").strip():
            continue
        if item.get("Ativo") is False:
            continue
        nomes = [item.get("Nome"), *aliases_catalogo_atomicos(item)]
        if chave not in {normalizar_identidade_produto(x) for x in nomes}:
            continue
        ident = str(item.get("biblioteca_3d_id"))
        if ident not in ids:
            ids.add(ident)
            candidatos.append(item)
    # Ambiguidade nunca resolve automaticamente.
    if len(candidatos) != 1:
        return None
    item = candidatos[0]
    return {
        "biblioteca_3d_id": str(item.get("biblioteca_3d_id")),
        "nome": str(item.get("Nome") or ""),
        "subcategoria": str(item.get("Subcategoria") or "MODELOS 3D"),
        "descricao": str(item.get("DescricaoCurta") or item.get("Descricao") or "")[:300],
        "preco": str(item.get("Preco") or ""),
        "publicar_site": bool(item.get("PublicarSite", False)),
    }
