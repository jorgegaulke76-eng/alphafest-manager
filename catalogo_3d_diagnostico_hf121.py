"""HF121: diagnostico somente leitura de sincronizacao do Catalogo 3D.

Nao consulta arquivos privados nem realiza upload, publicacao ou escrita no banco.
Os estados descrevem metadados do catalogo oficial, nao o site publicado.
"""
from __future__ import annotations

from collections import Counter


def _chave(valor):
    return " ".join(str(valor or "").casefold().split())


def diagnosticar_catalogo_3d(modelos, catalogo):
    """Retorna linhas de conferencia sem modificar os objetos recebidos."""
    produtos = [p for p in (catalogo or []) if isinstance(p, dict)]
    ids = {}
    nomes = {}
    for p in produtos:
        pid = str(p.get("biblioteca_3d_id") or "").strip()
        if pid:
            ids.setdefault(pid, []).append(p)
        nome = _chave(p.get("Nome"))
        categoria = _chave(p.get("Categoria"))
        if nome and ("impress" in categoria and "3d" in categoria):
            nomes.setdefault(nome, []).append(p)

    validos = [m for m in (modelos or []) if isinstance(m, dict)]
    duplicados = Counter(_chave(m.get("nome")) for m in validos if _chave(m.get("nome")))
    linhas = []
    for m in validos:
        nome = str(m.get("nome") or "Modelo sem nome").strip()
        chave = _chave(nome)
        pid = str(m.get("id") or "").strip()
        correspondencias = ids.get(pid, []) if pid else []
        if not correspondencias:
            correspondencias = nomes.get(chave, []) if chave else []
        if duplicados.get(chave, 0) > 1 or len(correspondencias) > 1:
            estado = "Revisar duplicidade"
        elif not correspondencias:
            estado = "Sem vinculo oficial"
        else:
            produto = correspondencias[0]
            imagens = [x for x in (produto.get("Imagens") or []) if str(x or "").strip()]
            if produto.get("SeloAlphaFestHF120") and imagens:
                estado = "Selo HF120 registrado"
            elif not str(m.get("imagem_path") or "").strip():
                estado = "Sem origem privada para atualizar"
            else:
                estado = "Pendente de sincronizacao HF120"
        linhas.append({"Produto 3D": nome, "Situacao": estado, "ID": pid})
    return linhas
