"""HF137: selecao segura para revisao orientada do Catalogo 3D (somente leitura)."""
TIPOS_HF137 = ("Ficha e sincronização", "Ficha comercial", "Sincronização")
PRIORIDADES_HF137 = {
    "Sincronizacao e ficha": "Ficha e sincronização",
    "Ficha comercial": "Ficha comercial",
    "Sincronizacao": "Sincronização",
}

def pendencias_por_tipo_hf137(linhas, ids_validos):
    """Organiza somente os produtos pendentes com ID unico e valido na ordem da tela."""
    validos = set(ids_validos or ())
    vistos = set()
    grupos = {tipo: [] for tipo in TIPOS_HF137}
    for linha in (linhas or []):
        if not isinstance(linha, dict):
            continue
        identificador = str(linha.get("ID") or "").strip()
        tipo = PRIORIDADES_HF137.get(linha.get("Prioridade"))
        if not identificador or identificador not in validos or identificador in vistos or not tipo:
            continue
        vistos.add(identificador)
        grupos[tipo].append({
            "ID": identificador,
            "Produto": str(linha.get("Produto 3D") or "Produto sem nome"),
            "Orientações": str(linha.get("O que falta corrigir HF136") or "Conferir pendências"),
        })
    return grupos
