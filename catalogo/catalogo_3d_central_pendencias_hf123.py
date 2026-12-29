"""HF123: central consolidada de pendencias do Catalogo 3D, somente leitura.

Une diagnosticos de sincronizacao e comercial por posicao do modelo original.
Nao grava banco, nao baixa arquivos privados e nao publica produtos.
"""
from __future__ import annotations

from catalogo.catalogo_3d_diagnostico_hf121 import diagnosticar_catalogo_3d
from catalogo.catalogo_3d_conferencia_comercial_hf122 import diagnosticar_fichas_3d


def central_pendencias_3d(modelos, catalogo):
    """Une resultados na mesma ordem, sem associar produtos pelo nome duplicado."""
    lista = [m for m in (modelos or []) if isinstance(m, dict)]
    sync = diagnosticar_catalogo_3d(lista, catalogo)
    fichas = diagnosticar_fichas_3d(lista)
    linhas = []
    for modelo, estado_sync, ficha in zip(lista, sync, fichas):
        estado = estado_sync["Situacao"]
        comercial = ficha["Situação comercial"]
        pendente_sync = estado != "Selo HF120 registrado"
        pendente_ficha = comercial == "Revisar ficha"
        # Preco sob consulta e uma escolha comercial, nao uma pendencia obrigatoria.
        if pendente_sync and pendente_ficha:
            prioridade = "Sincronizacao e ficha"
        elif pendente_sync:
            prioridade = "Sincronizacao"
        elif pendente_ficha:
            prioridade = "Ficha comercial"
        else:
            prioridade = "Sem pendencia obrigatoria"
        # HF126: recalcula o acompanhamento a partir dos dados da leitura atual.
        # Nao altera dados nem presume que houve salvamento.
        faltas = [
            item.strip() for item in str(ficha["Pendências"] or "").split(";")
            if item.strip() and item.strip() not in ("Preço sob consulta", "Nenhuma")
        ]
        if pendente_sync and pendente_ficha:
            acompanhamento = "Corrigir ficha e conferir sincronização"
        elif pendente_ficha:
            acompanhamento = "Corrigir ficha"
        elif pendente_sync:
            acompanhamento = "Ficha conferida; sincronização pendente"
        else:
            acompanhamento = "Sem pendências obrigatórias"
        linhas.append({
            "Acompanhamento HF126": acompanhamento,
            "Campos comerciais pendentes": len(faltas),
            "Subcategoria": (
                str((modelo.get("catalogo_comercial") or {}).get("Subcategoria") or "").strip()
                if isinstance(modelo.get("catalogo_comercial"), dict) else ""
            ) or "Sem subcategoria",
            "ID": str(modelo.get("id") or "").strip(),
            "Produto 3D": estado_sync["Produto 3D"],
            "Prioridade": prioridade,
            "Sincronização": estado,
            "Ficha comercial": comercial,
            "Preço": ficha["Preço"],
            "Detalhes": ficha["Pendências"],
        })
    # HF136: adicionar orientacoes somente leitura, mostradas na tabela existente.
    from catalogo.catalogo_3d_acoes_hf136 import adicionar_acoes_pendentes_3d
    return adicionar_acoes_pendentes_3d(linhas)


def filtrar_pendencias_3d(linhas, filtro="Todas", busca=""):
    """Filtra so os dados apresentados, sem alterar resultados armazenados."""
    termo = str(busca or "").strip().casefold()
    opcao = str(filtro or "Todas")
    return [
        dict(linha) for linha in (linhas or [])
        if (opcao == "Todas" or linha.get("Prioridade") == opcao)
        and (not termo or termo in str(linha.get("Produto 3D") or "").casefold()
             or termo in str(linha.get("ID") or "").casefold())
    ]


def indicadores_central_3d(linhas):
    """HF127: quatro indicadores consolidados da fotografia atual, sem mutacao.

    Fichas completas podem ter sincronizacao pendente. Por isso, os totais
    comerciais somam o total, e a sincronizacao e uma dimensao independente.
    'Preco sob consulta' nao torna uma ficha incompleta.
    """
    registros = [linha for linha in (linhas or []) if isinstance(linha, dict)]
    incompletas = sum(
        linha.get("Ficha comercial") == "Revisar ficha"
        for linha in registros
    )
    sincronizacoes_pendentes = sum(
        linha.get("Sincronização") != "Selo HF120 registrado"
        for linha in registros
    )
    return {
        "Total de produtos 3D": len(registros),
        "Fichas completas": len(registros) - incompletas,
        "Fichas incompletas": incompletas,
        "Sincronizações pendentes": sincronizacoes_pendentes,
    }



def somente_fichas_incompletas_3d(linhas):
    """HF129: filtra fichas comerciais pendentes sem tocar nas entradas.

    Inclui fichas que tambem tem sincronizacao pendente; nao confunde
    estado comercial com a classificacao de prioridade combinada.
    """
    return [
        dict(linha) for linha in (linhas or []) if isinstance(linha, dict)
        and linha.get("Ficha comercial") == "Revisar ficha"
    ]


# HF130: classificacao operacional consultiva; nao representa prazo ou SLA.
NIVEIS_URGENCIA_HF130 = {
    "Sincronizacao e ficha": ("Alta", 0),
    "Ficha comercial": ("Media - ficha", 1),
    "Sincronizacao": ("Media - sincronizacao", 2),
    "Sem pendencia obrigatoria": ("Conferida", 3),
}


def ordenar_pendencias_por_urgencia_3d(linhas):
    """Ordena copias sem alterar a origem e preserva ordem entre empates.

    A combinacao das duas pendencias vem primeiro, seguida por correcoes
    comerciais, sincronizacao isolada e fichas conferidas. Quantidade de
    campos pendentes desempata apenas dentro da mesma prioridade.
    """
    registros = [dict(linha) for linha in (linhas or []) if isinstance(linha, dict)]

    def chave(linha):
        nivel = NIVEIS_URGENCIA_HF130.get(
            linha.get("Prioridade"), ("Revisar classificacao", 4)
        )[1]
        try:
            campos = max(0, int(linha.get("Campos comerciais pendentes") or 0))
        except (TypeError, ValueError):
            campos = 0
        return (nivel, -campos)

    return sorted(registros, key=chave)


def urgencia_pendencia_3d(linha):
    """Rotulo explicativo sem gravar nem atribuir urgencia real ao cliente."""
    return NIVEIS_URGENCIA_HF130.get(
        (linha or {}).get("Prioridade"), ("Revisar classificacao", 4)
    )[0]


def resumo_pendencias_por_subcategoria_3d(linhas):
    """HF131: fotografia por subcategoria comercial, somente leitura.

    "Sem subcategoria" e um grupo explicito; sincronizacao e ficha
    comercial podem estar pendentes no mesmo produto.
    """
    grupos = {}
    for linha in (linhas or []):
        if not isinstance(linha, dict):
            continue
        raw = str(linha.get("Subcategoria") or "").strip()
        categoria = raw if raw and raw.casefold() not in (
            "não informado", "nao informado", "a definir", "pendente"
        ) else "Sem subcategoria"
        if categoria not in grupos:
            grupos[categoria] = {
                "Subcategoria": categoria,
                "Produtos": 0,
                "Fichas incompletas": 0,
                "Sincronizações pendentes": 0,
            }
        grupo = grupos[categoria]
        grupo["Produtos"] += 1
        grupo["Fichas incompletas"] += int(linha.get("Ficha comercial") == "Revisar ficha")
        grupo["Sincronizações pendentes"] += int(
            linha.get("Sincronização") != "Selo HF120 registrado"
        )
    resumo_ordenado = sorted(
        grupos.values(),
        key=lambda grupo: (
            -grupo["Fichas incompletas"],
            -grupo["Sincronizações pendentes"],
            grupo["Subcategoria"].casefold(),
        ),
    )
    # HF138: complementa o resumo existente com progresso sem contagem dupla.
    from catalogo.catalogo_3d_resumo_hf138 import detalhar_resumo_subcategorias_hf138
    return detalhar_resumo_subcategorias_hf138(linhas, resumo_ordenado)


def filtrar_subcategoria_pendente_3d(linhas, subcategoria="Todas", apenas_pendentes=True):
    """HF132: restringe a visualizacao por subcategoria, sem alterar dados.

    Quando apenas_pendentes, considera tanto ficha comercial quanto
    sincronizacao; o preco sob consulta nao constitui pendencia.
    """
    opcao = str(subcategoria or "Todas").strip()
    selecionadas = []
    for linha in (linhas or []):
        if not isinstance(linha, dict):
            continue
        categoria = str(linha.get("Subcategoria") or "").strip() or "Sem subcategoria"
        if opcao != "Todas" and categoria != opcao:
            continue
        if apenas_pendentes and linha.get("Prioridade") == "Sem pendencia obrigatoria":
            continue
        selecionadas.append(dict(linha))
    return selecionadas
