"""HF238/HF239 — diagnósticos agregados da Agenda da Anna.

Dados de clientes nunca retornam. Somente leitura, sem rede ou banco.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from datetime import date, datetime, timedelta


def _entrega(valor):
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if not isinstance(valor, str):
        return None
    texto = valor.strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto[:10], formato).date()
        except (ValueError, TypeError):
            pass
    return None


def resumo_prazos_anna_hf238(linhas, hoje):
    """Contagens por LINHA de agenda, não por cliente ou pedido confirmado."""
    if type(hoje) is not date:
        raise ValueError("Data de referência inválida")
    contagens = {
        "Linhas na agenda": 0,
        "Entregas vencidas": 0,
        "Entregas previstas hoje": 0,
        "Entregas nos próximos 2 dias": 0,
        "Sem data de entrega válida": 0,
        "Linhas sem número de proposta": 0,
        "Números repetidos a conferir": 0,
    }
    numeros = Counter()
    if not isinstance(linhas, (list, tuple)):
        linhas = list(linhas or ())
    for linha in linhas:
        if not isinstance(linha, Mapping):
            continue
        contagens["Linhas na agenda"] += 1
        numero = linha.get("numero_proposta")
        numero = numero.strip() if isinstance(numero, str) else ""
        if numero in ("", "—", "-", "SEM-NUMERO", "SEM-NÚMERO"):
            contagens["Linhas sem número de proposta"] += 1
        else:
            numeros[numero] += 1
        entrega = _entrega(linha.get("data_entrega_obj"))
        if entrega is None:
            entrega = _entrega(linha.get("data_entrega"))
        if entrega is None:
            contagens["Sem data de entrega válida"] += 1
        elif entrega < hoje:
            contagens["Entregas vencidas"] += 1
        elif entrega == hoje:
            contagens["Entregas previstas hoje"] += 1
        elif entrega <= hoje + timedelta(days=2):
            contagens["Entregas nos próximos 2 dias"] += 1
    contagens["Números repetidos a conferir"] = sum(n > 1 for n in numeros.values())
    prioridades = []
    if contagens["Entregas vencidas"]:
        prioridades.append("Conferir prazos vencidos e etapas oficiais")
    if contagens["Entregas previstas hoje"]:
        prioridades.append("Conferir entregas programadas para hoje")
    if contagens["Entregas nos próximos 2 dias"]:
        prioridades.append("Preparar saídas dos próximos dois dias")
    if contagens["Sem data de entrega válida"]:
        prioridades.append("Conferir datas de entrega ausentes")
    if contagens["Linhas sem número de proposta"] or contagens["Números repetidos a conferir"]:
        prioridades.append("Conferir identificação dos pedidos no Histórico")
    if not prioridades:
        prioridades.append("Nenhum alerta de prazo nesta leitura; conferir demais tarefas")
    return {"linhas": [{"Conferência": k, "Total": v} for k, v in contagens.items()],
            "prioridades": prioridades, "unidade": "linhas de agenda",
            "sem_alteracoes": True, "alertas_nao_sao_pedidos_distintos": True}


def conferir_snapshot_anna_hf239(snapshot, hoje, agora):
    """Confere apenas o timestamp/estrutura, não afirma confiabilidade do banco."""
    if type(hoje) is not date or not isinstance(agora, datetime) or agora.tzinfo is None:
        return {"situacao": "Não verificável", "detalhe": "Referência de data sem fuso válido."}
    if not isinstance(snapshot, Mapping):
        return {"situacao": "Sem fotografia", "detalhe": "Nenhuma abertura registrada foi informada."}
    if not isinstance(snapshot.get("linhas"), list):
        return {"situacao": "Não verificável", "detalhe": "Estrutura da fotografia não verificável."}
    raw = snapshot.get("registrado_em")
    if not isinstance(raw, str) or len(raw) > 90:
        return {"situacao": "Não verificável", "detalhe": "Carimbo da fotografia ausente ou inválido."}
    try:
        instante = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except (ValueError, OverflowError):
        return {"situacao": "Não verificável", "detalhe": "Carimbo da fotografia inválido."}
    if instante.tzinfo is None or instante.utcoffset() is None:
        return {"situacao": "Não verificável", "detalhe": "Carimbo sem fuso; validar manualmente."}
    try:
        horario_local = instante.astimezone(agora.tzinfo)
    except (ValueError, OverflowError):
        return {"situacao": "Não verificável", "detalhe": "Carimbo inconsistente."}
    if horario_local.date() != hoje or instante > agora:
        return {"situacao": "Revisão necessária", "detalhe": "Fotografia fora do dia ou com horário futuro."}
    return {"situacao": "Registro datado hoje",
            "detalhe": "Data interna coerente; não comprova completude nem recuperação da fotografia."}
