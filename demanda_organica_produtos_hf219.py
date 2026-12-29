"""HF219 — interesse declarado x aprovacoes no Catálogo público AlphaFest.

Somente leitura. Sinais exigem IDs unicos de atendimento e correspondencia
EXATA a um produto publicado. Nao rastreia visitantes nem envia mensagens.
Nao estima receita, lucro, causalidade ou conversao por produto.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping

from catalogo.catalogo_orcamento_service import (
    aliases_catalogo_atomicos, normalizar_identidade_produto,
)

_ETAPAS_DESCARTADAS = frozenset({
    "descartada", "recusada", "duplicada", "spam",
})
_MAX_NOME = 100
_MAX_DESTAQUES = 5
_AMOSTRA_MINIMA = 3


def _nome_publico(produto):
    if not isinstance(produto, Mapping):
        return ""
    if produto.get("PublicarSite") is not True or produto.get("Ativo") is False:
        return ""
    nome = produto.get("Nome")
    if not isinstance(nome, str):
        return ""
    nome = " ".join(nome.split())
    if not 2 <= len(nome) <= _MAX_NOME:
        return ""
    return nome


def _construir_indice(catalogo):
    """A colisao de dois produtos em qualquer nome/alias fica ambigua."""
    names = {}
    identities = defaultdict(set)
    for pos, registro in enumerate(catalogo or []):
        nome = _nome_publico(registro)
        if not nome:
            continue
        names[pos] = nome
        for termo in (nome, *aliases_catalogo_atomicos(registro)):
            chave = normalizar_identidade_produto(termo)
            if chave:
                identities[chave].add(pos)
    unicos = {chave: next(iter(ids)) for chave, ids in identities.items()
              if len(ids) == 1}
    ambiguos = {chave for chave, ids in identities.items() if len(ids) > 1}
    return names, unicos, ambiguos


def _contagem_aprovada(relatorio, indice, ambiguos):
    """HF66 agrega por nome; max entre aliases evita soma duplicada do mesmo pedido."""
    resultados = defaultdict(int)
    for linha in (relatorio or {}).get("por_produto") or ():
        if not isinstance(linha, Mapping):
            continue
        produto = linha.get("Produto")
        if not isinstance(produto, str):
            continue
        chave = normalizar_identidade_produto(produto)
        valor = linha.get("Pedidos aprovados")
        if chave not in indice or chave in ambiguos:
            continue
        if type(valor) is not int or not 0 <= valor <= 1000000:
            continue
        id_prod = indice[chave]
        resultados[id_prod] = max(resultados[id_prod], valor)
    return resultados


def sinais_demanda_organica_hf219(atendimentos, relatorio, catalogo):
    """Retorna somente nomes aprovados para publicacao e contagens agregadas."""
    names, indice, ambiguos = _construir_indice(catalogo)
    aprovado = _contagem_aprovada(relatorio, indice, ambiguos)
    contagem_ids = Counter()
    for item in atendimentos or ():
        if not isinstance(item, Mapping):
            continue
        valor = item.get("id")
        if isinstance(valor, (str, int)) and not isinstance(valor, bool):
            key = str(valor).strip()
            if key:
                contagem_ids[key] += 1

    por_produto = defaultdict(set)
    qualidade = {
        "atendimentos_sem_id": 0,
        "atendimentos_id_duplicado": 0,
        "interesses_sem_correspondencia": 0,
        "interesses_com_alias_ambiguo": 0,
        "interesses_em_etapas_descartadas": 0,
    }
    for item in atendimentos or ():
        if not isinstance(item, Mapping):
            continue
        interesse = item.get("produto_interesse")
        if not isinstance(interesse, str) or not interesse.strip():
            continue
        etapa = str(item.get("etapa_captacao") or "").strip().casefold()
        if etapa in _ETAPAS_DESCARTADAS:
            qualidade["interesses_em_etapas_descartadas"] += 1
            continue
        raw_id = item.get("id")
        aid = str(raw_id).strip() if (
            isinstance(raw_id, (str, int)) and not isinstance(raw_id, bool)
        ) else ""
        if not aid:
            qualidade["atendimentos_sem_id"] += 1
            continue
        if contagem_ids[aid] != 1:
            qualidade["atendimentos_id_duplicado"] += 1
            continue
        chave = normalizar_identidade_produto(interesse)
        if chave in ambiguos:
            qualidade["interesses_com_alias_ambiguo"] += 1
            continue
        if chave not in indice:
            qualidade["interesses_sem_correspondencia"] += 1
            continue
        por_produto[indice[chave]].add(aid)

    oportunidades = []
    for pid, ids in por_produto.items():
        interesse = len(ids)
        if interesse < _AMOSTRA_MINIMA:
            continue
        aprovados_min = aprovado.get(pid, 0)
        junto = aprovados_min >= _AMOSTRA_MINIMA
        oportunidades.append({
            "Produto": names[pid],
            "Atendimentos com interesse": interesse,
            "Pedidos aprovados (limite inferior)": aprovados_min,
            "Sinal": (
                "Interesse + histórico de aprovação" if junto
                else "Interesse recorrente sem amostra de aprovação"
            ),
            "Próxima ação manual": (
                "Conferir fotos oficiais e testar um post orgânico com autorização."
                if junto else
                "Conferir apresentação, descrição e disponibilidade no catálogo."
            ),
            "_prioridade": 0 if junto else 1,
        })
    oportunidades.sort(key=lambda x: (
        x["_prioridade"],
        -x["Atendimentos com interesse"],
        -x["Pedidos aprovados (limite inferior)"],
        x["Produto"].casefold(),
    ))
    for row in oportunidades:
        row.pop("_prioridade", None)

    return {
        "destaques": oportunidades[:_MAX_DESTAQUES],
        "produtos_catalogo_publico": len(names),
        "produtos_com_interesse_minimo": len(oportunidades),
        "amostra_minima": _AMOSTRA_MINIMA,
        "qualidade": qualidade,
        "somente_leitura": True,
        "publicacao_automatica": False,
        "contato_automatico": False,
        "conversao_por_produto_comprovada": False,
        "observacao": (
            "Atendimento com interesse nao e visita nem cliente unico. "
            "Pedidos aprovados sao o minimo observado por uma denominacao do produto: "
            "aliases nao sao somados para evitar duplicacao. "
            "Somente produtos marcados para o site, com correspondencia exata e "
            "pelo menos 3 atendimentos de ID unico entram nos destaques. "
            "Nenhuma sugestao comprova lucro, tendencia de mercado ou causalidade."
        ),
    }
