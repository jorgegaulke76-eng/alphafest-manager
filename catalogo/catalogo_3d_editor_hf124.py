"""HF124: localiza um produto existente para abrir seu editor sem gravar dados."""
from collections import Counter


def ids_editaveis(modelos):
    """Aceita apenas IDs não vazios e únicos no catálogo privado."""
    itens = [m for m in (modelos or []) if isinstance(m, dict)]
    contagem = Counter(str(m.get("id") or "").strip() for m in itens)
    return {
        chave: str(m.get("nome") or "Modelo 3D").strip()
        for m in itens
        if (chave := str(m.get("id") or "").strip()) and contagem[chave] == 1
    }


def priorizar_modelo_para_edicao(filtrados, biblioteca, modelo_id):
    """Traz o produto indicado para o início sem duplicar e sem alterar entradas."""
    itens = [m for m in (filtrados or []) if isinstance(m, dict)]
    alvo_id = str(modelo_id or "").strip()
    mapa = ids_editaveis(biblioteca)
    if not alvo_id or alvo_id not in mapa:
        return list(itens)
    correspondencias = [
        m for m in biblioteca
        if isinstance(m, dict) and str(m.get("id") or "").strip() == alvo_id
    ]
    if len(correspondencias) != 1:
        return list(itens)
    return [correspondencias[0]] + [
        m for m in itens if str(m.get("id") or "").strip() != alvo_id
    ]
