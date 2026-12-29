"""HF139: prioridades consultivas por subcategoria do Catalogo 3D.

Ordena o resumo HF138 sem alterar os registros. A pontuacao nao e SLA,
previsao de vendas nem estimativa de tempo de trabalho.
"""
from __future__ import annotations


def prioridades_subcategorias_hf139(resumo):
    """Pendente e contado uma vez, mesmo quando possui duas falhas."""
    resultado = []
    for linha in (resumo or []):
        if not isinstance(linha, dict):
            continue
        try:
            pendentes = max(0, int(linha.get("Produtos pendentes") or 0))
            combinadas = max(0, int(linha.get("Ficha e sincronização pendentes") or 0))
            so_ficha = max(0, int(linha.get("Apenas ficha pendente") or 0))
            so_sync = max(0, int(linha.get("Apenas sincronização pendente") or 0))
            total = max(0, int(linha.get("Produtos") or 0))
        except (TypeError, ValueError):
            continue
        if not pendentes:
            continue
        pendentes = min(pendentes, total) if total else pendentes
        nome = str(linha.get("Subcategoria") or "").strip() or "Sem subcategoria"
        # Critério transparente: mais pendentes; depois casos de dois problemas.
        # O tamanho nao implica dificuldade, renda ou prazo de reparacao.
        ordem = (pendentes, combinadas, so_ficha, so_sync)
        resultado.append({
            "Subcategoria": nome,
            "Produtos pendentes": pendentes,
            "Ficha e sincronização": combinadas,
            "Apenas ficha": so_ficha,
            "Apenas sincronização": so_sync,
            "Produtos conferidos": max(0, int(linha.get("Produtos conferidos") or 0)),
            "Conclusão (%)": linha.get("Conclusão (%)", 0.0),
            "_ordem_hf139": ordem,
        })
    resultado.sort(key=lambda x: (
        -x["_ordem_hf139"][0], -x["_ordem_hf139"][1],
        -x["_ordem_hf139"][2], -x["_ordem_hf139"][3],
        x["Subcategoria"].casefold(),
    ))
    for indice, linha in enumerate(resultado, 1):
        linha.pop("_ordem_hf139")
        linha["Prioridade de revisão"] = indice
    return resultado
