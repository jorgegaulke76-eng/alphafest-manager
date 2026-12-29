"""HF141: navegar pendencias de uma subcategoria sem editar nem salvar."""
def proximo_pendente_subcategoria_hf141(linhas, ids_validos, subcategoria, ultimo_id=""):
    """Seleciona ID valido na ordem exibida, sempre dentro da subcategoria.

    Se o ultimo revisado deixou de ser pendente, recomeca pelo primeiro atual.
    Retorna vazio no fim da sequencia sem voltar ao inicio automaticamente.
    """
    escolha = str(subcategoria or "").strip()
    if not escolha or escolha == "Todas":
        return ""
    validos = set(ids_validos or ())
    encontrados = set()
    pendentes = []
    for linha in (linhas or []):
        if not isinstance(linha, dict):
            continue
        pid = str(linha.get("ID") or "").strip()
        if (
            not pid or pid not in validos or pid in encontrados
            or str(linha.get("Subcategoria") or "").strip() != escolha
            or linha.get("Prioridade") == "Sem pendencia obrigatoria"
        ):
            continue
        encontrados.add(pid)
        pendentes.append(pid)
    ultimo = str(ultimo_id or "").strip()
    if not pendentes:
        return ""
    if ultimo in pendentes:
        indice = pendentes.index(ultimo) + 1
        return pendentes[indice] if indice < len(pendentes) else ""
    return pendentes[0]
