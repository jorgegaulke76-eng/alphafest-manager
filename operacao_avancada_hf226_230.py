"""HF226-HF230 — diagnósticos operacionais com dados existentes.

Funções puras: sem I/O, mutações, contatos, publicação ou ações de produção.
Os resultados são agregados e nunca retornam IDs ou dados pessoais.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from datetime import date, datetime
import math

from conferencia_consistencia_pedidos_hf217 import conferencia_consistencia_hf217
from fluxo_operacional_service import normalizar_status_fluxo


def desempenho_hf226(segundos):
    """Duração pontual de cálculo, NÃO um benchmark geral da aplicação."""
    if type(segundos) not in (int, float) or not math.isfinite(segundos) or segundos < 0:
        return {"estado": "Não medido", "tempo_ms": None, "comparacao_historica": False}
    return {"estado": "Medição pontual", "tempo_ms": round(segundos * 1000, 1),
            "comparacao_historica": False}


def layout_executivo_hf227():
    """Grupos menores que as 5 colunas legadas; Streamlit empilha no mobile."""
    return ((3, 2), (3, 2))


def _numero_proposta(valor):
    if type(valor) is int and valor > 0:
        return str(valor)
    if not isinstance(valor, str):
        return None
    numero = valor.strip()
    if not numero or numero.casefold() in ("sem-numero", "sem-número", "none", "null", "n/a"):
        return None
    return numero


def qualidade_comercial_hf228(historico):
    """Triagem agregada de cadastros; possíveis colisões não provam pedidos duplicados."""
    registros = historico if isinstance(historico, (list, tuple)) else ()
    frequencia = Counter()
    sem_numero = 0
    invalidos = 0
    avaliados = 0
    for item in registros:
        if not isinstance(item, Mapping):
            invalidos += 1
            continue
        avaliados += 1
        numero = _numero_proposta(item.get("numero_proposta"))
        if numero is None:
            sem_numero += 1
        else:
            frequencia[numero] += 1
    consistencia = conferencia_consistencia_hf217(registros)
    flags = {
        "Registros sem número válido": sem_numero,
        "Números repetidos para conferir": sum(n > 1 for n in frequencia.values()),
        "Alias de status em conflito": consistencia["registros_com_alias_status_conflitante"],
        "Marcadores de status ambíguos": consistencia["registros_com_marcador_status_ambiguo"],
        "Cancelados com progresso a conferir": consistencia["cancelados_com_progresso_operacional"],
        "Entregues sem pronto explícito": consistencia["entregues_sem_pronto_explicito"],
        "Registros com estrutura inválida": invalidos,
    }
    return {
        "registros_avaliados": avaliados,
        "sinais": [{"Conferência": nome, "Ocorrências": quantidade}
                  for nome, quantidade in flags.items()],
        "sinais_somados": sum(flags.values()),
        "sinais_sobrepostos": True,
        "dados_alterados": False,
        "revisao_humana_necessaria": bool(sum(flags.values())),
    }


def _data_entrega(valor):
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if not isinstance(valor, str):
        return None
    texto = valor.strip()[:10]
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            pass
    return None


def resumo_producao_hf229(tarefas, hoje):
    """Contagens por TAREFA, não por pedido. Dados do Fluxo não são gravados."""
    if not isinstance(hoje, date) or isinstance(hoje, datetime):
        raise ValueError("Data de referência inválida")
    linhas = tarefas if isinstance(tarefas, (list, tuple)) else ()
    totais = {
        "Tarefas ativas": 0,
        "Tarefas em atraso": 0,
        "Tarefas com entrega hoje": 0,
        "Tarefas sem data válida": 0,
        "Tarefas prontas": 0,
        "Tarefas sem etapa explícita": 0,
    }
    for tarefa in linhas:
        if not isinstance(tarefa, Mapping) or tarefa.get("ativa") is False:
            continue
        fase_raw = tarefa.get("status")
        fase = normalizar_status_fluxo(fase_raw)
        if fase == "Entregue":
            continue
        totais["Tarefas ativas"] += 1
        if fase == "Pronto":
            totais["Tarefas prontas"] += 1
        if not isinstance(fase_raw, str) or not fase_raw.strip():
            totais["Tarefas sem etapa explícita"] += 1
        entrega = _data_entrega(tarefa.get("data_entrega"))
        if entrega is None:
            totais["Tarefas sem data válida"] += 1
        elif entrega < hoje:
            totais["Tarefas em atraso"] += 1
        elif entrega == hoje:
            totais["Tarefas com entrega hoje"] += 1
    return {"linhas": [{"Situação": k, "Total": v} for k, v in totais.items()],
            "totais": totais, "unidade": "tarefas, não pedidos",
            "dados_alterados": False}


def confiabilidade_hf230(qualidade, producao, tempo=None):
    """Sinal de conferência, nunca atestado de disponibilidade ou backup."""
    if not isinstance(qualidade, Mapping) or not isinstance(producao, Mapping):
        return {"estado": "Aguardando conferência manual",
                "orientacao": "Abrir a conferência comercial para avaliar os dados atuais.",
                "backup_real_comprovado": False, "dados_alterados": False}
    sinais = qualidade.get("sinais_somados")
    totais = producao.get("totais")
    atrasados = totais.get("Tarefas em atraso") if isinstance(totais, Mapping) else None
    if (type(sinais) is not int or sinais < 0 or
            type(atrasados) is not int or atrasados < 0):
        estado = "Indicadores não verificáveis"
        orientacao = "Revisar a origem dos indicadores antes de concluir a análise."
    elif sinais or atrasados:
        estado = "Conferência recomendada"
        orientacao = "Revisar inconsistências comerciais e prazos na operação."
    else:
        estado = "Sem alertas nesses indicadores"
        orientacao = "Resultado limitado à leitura atual; backups e integrações não validados."
    return {"estado": estado, "orientacao": orientacao,
            "backup_real_comprovado": False, "dados_alterados": False}
