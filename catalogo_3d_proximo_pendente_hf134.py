"""HF134: escolha do proximo produto pendente, sem editar ou salvar automaticamente."""

def proximo_produto_pendente_3d(linhas, ids_validos, ultimo_id=""):
    """Seleciona o proximo ID unico com pendencia na ordem visual.

    Se o ultimo item corrigido saiu da lista, usa o primeiro pendente.
    IDs ausentes ou duplicados devem ser excluidos por ids_validos.
    """
    validos = set(ids_validos or ())
    vistos = set()
    pendentes = []
    for linha in (linhas or []):
        if not isinstance(linha, dict):
            continue
        codigo = str(linha.get("ID") or "").strip()
        if (
            not codigo or codigo not in validos or codigo in vistos
            or linha.get("Prioridade") == "Sem pendencia obrigatoria"
        ):
            continue
        pendentes.append(codigo)
        vistos.add(codigo)
    ultimo = str(ultimo_id or "").strip()
    if not pendentes:
        return ""
    if ultimo in pendentes:
        idx = pendentes.index(ultimo) + 1
        return pendentes[idx] if idx < len(pendentes) else ""
    return pendentes[0]
