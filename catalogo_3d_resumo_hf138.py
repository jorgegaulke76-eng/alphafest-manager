"""HF138: indicadores de progresso por subcategoria, somente leitura.

Complementa o resumo HF131 sem modificar registros nem fazer escritas no banco.
Ficha e sincronizacao podem estar pendentes no mesmo produto; o total pendente
conta cada produto uma unica vez.
"""
from __future__ import annotations


def detalhar_resumo_subcategorias_hf138(linhas, resumo_hf131):
    agrupados = {}
    for linha in (linhas or []):
        if not isinstance(linha, dict):
            continue
        raw = str(linha.get("Subcategoria") or "").strip()
        categoria = raw if raw and raw.casefold() not in (
            "não informado", "nao informado", "a definir", "pendente"
        ) else "Sem subcategoria"
        if categoria not in agrupados:
            agrupados[categoria] = {
                "Produtos conferidos": 0,
                "Produtos pendentes": 0,
                "Ficha e sincronização pendentes": 0,
                "Apenas ficha pendente": 0,
                "Apenas sincronização pendente": 0,
            }
        estado = agrupados[categoria]
        ficha = linha.get("Ficha comercial") == "Revisar ficha"
        sync = linha.get("Sincronização") != "Selo HF120 registrado"
        if ficha or sync:
            estado["Produtos pendentes"] += 1
            if ficha and sync:
                estado["Ficha e sincronização pendentes"] += 1
            elif ficha:
                estado["Apenas ficha pendente"] += 1
            else:
                estado["Apenas sincronização pendente"] += 1
        else:
            estado["Produtos conferidos"] += 1
    saida = []
    for resumo in (resumo_hf131 or []):
        if not isinstance(resumo, dict):
            continue
        grupo = str(resumo.get("Subcategoria") or "Sem subcategoria")
        detalhes = agrupados.get(grupo, {})
        n = int(resumo.get("Produtos") or 0)
        conferidos = detalhes.get("Produtos conferidos", 0)
        saida.append({
            **resumo,
            "Produtos conferidos": conferidos,
            "Produtos pendentes": detalhes.get("Produtos pendentes", 0),
            "Conclusão (%)": round(100.0 * conferidos / n, 1) if n else 0.0,
            "Ficha e sincronização pendentes": detalhes.get("Ficha e sincronização pendentes", 0),
            "Apenas ficha pendente": detalhes.get("Apenas ficha pendente", 0),
            "Apenas sincronização pendente": detalhes.get("Apenas sincronização pendente", 0),
        })
    return saida
