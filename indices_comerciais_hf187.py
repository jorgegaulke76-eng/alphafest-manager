"""HF187: cache de leitura calculado uma unica vez por renderizacao.

Nao usa caches persistentes, banco ou rede: mudancas no Historico sao refletidas
no proximo rerun normal do Streamlit.
"""
from collections import defaultdict
from collections.abc import Mapping


def agrupar_por_origem_hf187(captacoes, origem_fn):
    """Agrupa em uma passagem, sem editar os atendimentos."""
    grupos = defaultdict(list)
    for item in captacoes or ():
        if isinstance(item, Mapping):
            grupos[origem_fn(item)].append(item)
    return dict(grupos)


def resumir_aprovacoes_hf187(propostas_map, aprovada_fn, valor_fn):
    """Calcula aprovadas e valores uma vez por ID vinculado.

    O resumo nao carrega nomes ou telefones, apenas IDs ja existentes e totais.
    """
    aprovadas = {}
    valores = {}
    for aid in propostas_map or {}:
        if not str(aid or "").strip():
            continue
        lista = list(aprovada_fn({"id": aid}, propostas_map))
        aprovadas[aid] = bool(lista)
        valores[aid] = sum(valor_fn(proposta) for proposta in lista)
    return {"venda_por_id": aprovadas, "valor_por_id": valores}
