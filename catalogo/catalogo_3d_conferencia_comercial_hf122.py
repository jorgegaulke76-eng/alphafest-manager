"""HF122: conferencia comercial do catalogo 3D, somente leitura.

Nao calcula ou altera valores: "sob consulta" e escolha comercial legitima.
"""
from __future__ import annotations


def _preenchido(valor):
    return bool(str(valor or "").strip()) and str(valor).strip().casefold() not in {
        "não informado", "nao informado", "a definir", "pendente"
    }


def diagnosticar_fichas_3d(modelos):
    """Inspeciona fichas existentes sem criar precos, custos ou tempos."""
    linhas = []
    for modelo in (modelos or []):
        if not isinstance(modelo, dict):
            continue
        comercial = modelo.get("catalogo_comercial")
        comercial = comercial if isinstance(comercial, dict) else {}
        pendencias = []
        preco = comercial.get("Preco")
        if not _preenchido(preco):
            pendencias.append("Preço sob consulta")
        tempo = comercial.get("TempoProducao") or modelo.get("tempo_impressao")
        if not _preenchido(tempo):
            pendencias.append("Tempo não informado")
        descricao = (comercial.get("DescricaoCurta")
                     or comercial.get("Descricao")
                     or modelo.get("descricao"))
        if not _preenchido(descricao):
            pendencias.append("Descrição pendente")
        if not _preenchido(comercial.get("Subcategoria")):
            pendencias.append("Subcategoria não definida")
        imagens = comercial.get("Imagens") or []
        if isinstance(imagens, str):
            imagens = [imagens]
        imagem = modelo.get("imagem_path") or modelo.get("imagem_publica") or (imagens[0] if imagens else None)
        if not _preenchido(imagem):
            pendencias.append("Sem imagem cadastrada")
        linhas.append({
            "Produto 3D": str(modelo.get("nome") or "Modelo sem nome").strip(),
            "Situação comercial": "Revisar ficha" if any(x != "Preço sob consulta" for x in pendencias) else "Conferida / sob consulta" if pendencias else "Conferida",
            "Preço": str(preco).strip() if _preenchido(preco) else "Sob consulta",
            "Pendências": "; ".join(pendencias) if pendencias else "Nenhuma",
        })
    return linhas
