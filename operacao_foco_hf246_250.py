"""HF246-HF250: leitura enxuta e conservadora de produção e atendimento.

Funções puras, sem persistência, acesso à rede, ações comerciais ou produção.
Contagens das filas podem representar linhas/tarefas e não pedidos distintos.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Iterable


FASES = ("Preparação / arte", "Para iniciar", "Em produção", "Pronto para entrega", "Revisar etapa")


def separar_urgencias_hf246(linhas: Iterable[dict] | None) -> dict[str, Any]:
    """Uma passagem na fila já ordenada; sem copiar dados pessoais para indicadores."""
    grupos: dict[str, list[dict]] = {"vencidos": [], "hoje": [], "proximos": []}
    for linha in linhas or ():
        if not isinstance(linha, Mapping):
            continue
        prioridade = linha.get("prioridade_hf41")
        grupo = {0: "vencidos", 1: "hoje", 2: "proximos"}.get(prioridade)
        if grupo:
            grupos[grupo].append(linha)
    return {
        "grupos": grupos,
        "total_linhas_criticas": sum(len(v) for v in grupos.values()),
        "unidade": "linhas da fila de produção",
    }


def abrir_prioridade_segura_hf247(linhas: Iterable[dict] | None, unicos: frozenset[str],
                                *, limite: int = 10) -> list[dict]:
    """Mostra somente números com identificação única no Histórico completo.

    Os números podem repetir-se por tarefa na fila; exibir apenas um por pedido.
    Em ambiguidade, não oferecer o botão de abertura direta.
    """
    maximo = max(0, min(100, int(limite)))
    if maximo == 0:
        return []
    saida: list[dict] = []
    vistos: set[str] = set()
    for item in linhas or ():
        if not isinstance(item, Mapping):
            continue
        numero = item.get("numero_proposta")
        if not isinstance(numero, str) or not numero.strip():
            continue
        numero = numero.strip()
        if numero not in unicos or numero in vistos:
            continue
        if item.get("prioridade_hf41") not in (0, 1, 2):
            continue
        vistos.add(numero)
        saida.append(dict(item))
        if len(saida) >= maximo:
            break
    return saida


def preparar_prioridades_visiveis_hf247(linhas: Iterable[dict] | None,
                                        unicos: frozenset[str], *, limite: int = 10) -> dict[str, Any]:
    """Mantém TODAS as urgências na contagem e as primeiras linhas à vista.

    Identificação ambígua impede apenas o atalho de abertura, nunca a
    exibição do alerta de prazo. A mesma proposta só ganha um atalho por fila.
    """
    maximo = max(0, min(100, int(limite)))
    itens: list[dict[str, Any]] = []
    vistos: set[str] = set()
    total = nao_navegaveis = 0
    for linha in linhas or ():
        if not isinstance(linha, Mapping) or linha.get("prioridade_hf41") not in (0, 1, 2):
            continue
        total += 1
        if len(itens) >= maximo:
            continue
        numero = linha.get("numero_proposta")
        numero = numero.strip() if isinstance(numero, str) else ""
        valido = numero not in ("", "-", "—", "SEM-NUMERO", "SEM-NÚMERO")
        pode_abrir = bool(valido and numero in unicos and numero not in vistos)
        if not valido:
            motivo = "Sem número válido: conferir identificação no Histórico."
        elif numero not in unicos:
            motivo = "Número ausente ou ambíguo no Histórico: conferir manualmente."
        elif numero in vistos:
            motivo = "Pedido repetido nesta fila: utilize o primeiro atalho."
        else:
            motivo = ""
        if numero:
            vistos.add(numero)
        exibido = dict(linha)
        exibido["pode_abrir_hf247"] = pode_abrir
        exibido["motivo_bloqueio_hf247"] = motivo
        itens.append(exibido)
        if not pode_abrir:
            nao_navegaveis += 1
    return {
        "itens": itens,
        "total_linhas_criticas": total,
        "linhas_nao_navegaveis_exibidas": nao_navegaveis,
        "linhas_fora_da_previa": max(0, total - len(itens)),
        "unidade": "linhas de urgência, não necessariamente pedidos distintos",
    }


def resumo_comercial_hf248(retornos: Iterable[dict] | None, *, limite_consulta: int = 200) -> dict[str, Any]:
    """Classificação em uma passagem, sem supor que uma consulta limitada é total."""
    total = pendentes = aguardando = prioritarios = 0
    para_acao: list[dict] = []
    for item in retornos or ():
        if not isinstance(item, Mapping):
            continue
        total += 1
        nivel = item.get("nivel")
        if nivel == "aguardar":
            aguardando += 1
        else:
            pendentes += 1
            if nivel in ("urgente", "alta"):
                prioritarios += 1
            para_acao.append(item)
    return {
        "linhas_consultadas": total, "pendentes": pendentes,
        "aguardando": aguardando, "prioritarios": prioritarios,
        "para_acao": para_acao,
        "consulta_possivelmente_limitada": total >= max(0, int(limite_consulta)),
        "unidade": "sinais comerciais consultados",
    }


def pagina_lista_hf249(items: list[dict], pagina: int, *, tamanho: int = 25) -> dict[str, Any]:
    """Paginador somente visual: preserva a ordem completa após busca."""
    quantidade = len(items)
    por_pagina = max(1, min(100, int(tamanho)))
    paginas = max(1, (quantidade + por_pagina - 1) // por_pagina)
    atual = max(1, min(paginas, int(pagina)))
    ini = (atual - 1) * por_pagina
    return {"itens": items[ini:ini + por_pagina], "pagina": atual,
            "paginas": paginas, "total": quantidade,
            "inicio": ini + 1 if quantidade else 0,
            "fim": min(ini + por_pagina, quantidade),
            "sem_ocultar_filtros": True}


def conferencias_etapas_hf250(linhas: Iterable[dict] | None) -> dict[str, Any]:
    """Matriz por etapa e prazo, sem inventar capacidade, custo ou tempo real."""
    categorias = {
        "Preparação / arte": [0, 0, 0, 0],
        "Para iniciar": [0, 0, 0, 0],
        "Em produção": [0, 0, 0, 0],
        "Pronto para entrega": [0, 0, 0, 0],
        "Revisar etapa": [0, 0, 0, 0],
    }
    nao_classificado = 0
    for item in linhas or ():
        if not isinstance(item, Mapping):
            continue
        fase = str(item.get("fase_nome_hf41") or "")
        if fase not in categorias:
            nao_classificado += 1
            continue
        prioridade = item.get("prioridade_hf41")
        if type(prioridade) is not int or prioridade not in (0, 1, 2):
            prioridade = 3
        categorias[fase][prioridade] += 1
    tabela = [
        {"Etapa indicada": fase, "Prazo vencido": soma[0],
         "Entrega hoje": soma[1], "Próximos 2 dias": soma[2],
         "Outras datas/sem data": soma[3]}
        for fase, soma in categorias.items()
    ]
    return {
        "linhas": tabela,
        "etapas_nao_classificadas": nao_classificado,
        "unidade": "linhas de produção, não horas ou capacidade",
        "comprovacao_de_trabalho_real": False,
    }
