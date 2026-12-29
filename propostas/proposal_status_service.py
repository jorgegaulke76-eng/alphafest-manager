"""20.4.9-I8.13.5-HF3 — regras puras de transição dos status oficiais.

A UI e a persistência ficam fora deste módulo. Aqui vivem apenas as regras
Aprovado -> Pago -> Pronto -> Entregue, carimbos e eventos decorrentes.
"""
from __future__ import annotations

from typing import Any, Callable

from propostas.proposal_status import resumo_status, proposta_concluida, proposta_faturamento_mensal, status_bool, valor_bool

STATUS_FIELDS = ("aprovado", "pago", "pronto", "entregue")
STATUS_DATE_FIELDS = {
    "aprovado": "aprovado_em",
    "pago": "pago_em",
    "pronto": "pronto_em",
    "entregue": "entregue_em",
}
STATUS_LABELS = {
    "aprovado": "Orçamento aprovado",
    "pago": "Pagamento confirmado",
    "pronto": "Pedido pronto",
    "entregue": "Entrega concluída",
}


def normalizar_status_desejados(aprovado: Any, pago: Any, pronto: Any, entregue: Any) -> dict[str, bool]:
    entregue_b = valor_bool(entregue)
    return {
        "aprovado": valor_bool(aprovado),
        "pago": valor_bool(pago),
        "pronto": valor_bool(pronto) or entregue_b,
        "entregue": entregue_b,
    }


def snapshot_status(proposta: dict[str, Any] | None) -> dict[str, bool]:
    estado = resumo_status(proposta or {})
    return {campo: bool(estado.get(campo)) for campo in STATUS_FIELDS}


def status_persistidos_correspondem(proposta: dict[str, Any] | None, desejados: dict[str, bool]) -> bool:
    if not isinstance(proposta, dict):
        return False
    atual = snapshot_status(proposta)
    return all(atual[campo] == bool(desejados.get(campo)) for campo in STATUS_FIELDS)


def exige_consumo_material(estado_antes: dict[str, bool] | None, desejados: dict[str, bool]) -> bool:
    estado_antes = estado_antes or {}
    return bool(desejados.get("pronto") or desejados.get("entregue")) and not bool(estado_antes.get("pronto"))



def aplicar_cancelamento_cliente(
    proposta: dict[str, Any],
    cancelado: Any,
    *,
    now_text: str,
    usuario: str,
    registrar_evento: Callable[[dict[str, Any], str, str], Any] | None = None,
) -> dict[str, Any]:
    """Aplica/remover o encerramento "Cancelado pelo cliente" sem apagar marcos históricos.

    Aprovado/Pago/Pronto/Entregue continuam representando fatos já ocorridos. O
    cancelamento apenas tira a proposta das filas operacionais por meio da Fonte
    Única de Status.
    """
    novo = valor_bool(cancelado)
    anterior = status_bool(proposta, "cancelado_cliente")
    if anterior == novo:
        return {"anterior": anterior, "novo": novo, "mudou": False}

    proposta["cancelado_cliente"] = novo
    if novo:
        # Guarda o estado comercial anterior para que uma eventual reabertura
        # restaure exatamente o que existia antes do cancelamento do cliente.
        proposta["cancelado_cliente_status_anterior"] = proposta.get("status_comercial", "")
        proposta["cancelado_cliente_encerrado_anterior"] = bool(valor_bool(proposta.get("encerrado")))
        proposta["cancelado_cliente_em"] = now_text
        proposta["cancelado_cliente_por"] = usuario
        proposta["status_comercial"] = "cancelado_cliente"
        proposta["encerrado"] = True
        texto = "Cancelado pelo cliente"
    else:
        proposta.pop("cancelado_cliente_em", None)
        proposta.pop("cancelado_cliente_por", None)
        status_atual = str(proposta.get("status_comercial") or "").strip().casefold()
        status_anterior = proposta.pop("cancelado_cliente_status_anterior", "")
        encerrado_anterior = bool(valor_bool(proposta.pop("cancelado_cliente_encerrado_anterior", False)))
        if status_atual in {"cancelado_cliente", "cancelado pelo cliente", "cancelada pelo cliente"}:
            proposta["status_comercial"] = status_anterior
        proposta["encerrado"] = encerrado_anterior
        texto = "Cancelamento pelo cliente desmarcado"

    if callable(registrar_evento):
        registrar_evento(proposta, texto, usuario)
    return {"anterior": anterior, "novo": novo, "mudou": True, "texto": texto}

def aplicar_status_na_proposta(
    proposta: dict[str, Any],
    desejados: dict[str, bool],
    *,
    now_text: str,
    usuario: str,
    registrar_evento: Callable[[dict[str, Any], str, str], Any] | None = None,
) -> dict[str, Any]:
    """Aplica transição no dicionário e devolve o contexto da mudança.

    Não grava banco e não registra auditoria externa. O callback de timeline é
    injetado pelo aplicativo para preservar o formato histórico já homologado.
    """
    anteriores = snapshot_status(proposta)
    antes_concluida = proposta_concluida(proposta)

    for campo in STATUS_FIELDS:
        proposta[campo] = bool(desejados.get(campo))

    # HF18: se uma proposta antes marcada como "não fechada" avançou depois
    # para pagamento/produção/entrega, remove os marcadores comerciais obsoletos
    # que poderiam escondê-la da Agenda/Fluxo. Cancelamentos explícitos não são
    # alterados aqui.
    reabriu_encerramento_comercial = False
    status_comercial = str(proposta.get("status_comercial") or "").strip().casefold()
    tinha_motivo_nao_fechado = (
        valor_bool(proposta.get("nao_fechado_pagamento"))
        or valor_bool(proposta.get("nao_fechado_sem_retorno"))
        or status_comercial.startswith("nao_fechado_")
        or status_comercial.startswith("não fechado")
        or status_comercial.startswith("encerrado")
    )
    if tinha_motivo_nao_fechado and (desejados.get("pago") or desejados.get("pronto") or desejados.get("entregue")):
        proposta["nao_fechado_pagamento"] = False
        proposta["nao_fechado_sem_retorno"] = False
        proposta["encerrado"] = False
        if (
            status_comercial.startswith("nao_fechado_")
            or status_comercial.startswith("não fechado")
            or status_comercial.startswith("encerrado")
        ):
            proposta["status_comercial"] = ""
        reabriu_encerramento_comercial = True

    mudancas: list[str] = []
    for campo in STATUS_FIELDS:
        valor_novo = bool(desejados.get(campo))
        valor_anterior = bool(anteriores.get(campo))
        campo_data = STATUS_DATE_FIELDS[campo]

        if valor_novo and not valor_anterior:
            if campo == "pronto":
                proposta["pronto_em"] = now_text
                proposta["pronto_por"] = usuario
                proposta["pronto_em_confiavel"] = True
            elif not proposta.get(campo_data):
                proposta[campo_data] = now_text
        elif not valor_novo and valor_anterior:
            proposta.pop(campo_data, None)
            if campo == "pronto":
                proposta.pop("pronto_por", None)
                proposta.pop("pronto_em_confiavel", None)

        if valor_anterior != valor_novo:
            texto = STATUS_LABELS[campo] if valor_novo else f"{STATUS_LABELS[campo]} desmarcado"
            mudancas.append(texto)
            if callable(registrar_evento):
                registrar_evento(proposta, texto, usuario)

    if reabriu_encerramento_comercial:
        mudancas.append("Encerramento comercial antigo removido após avanço do pedido")
        if callable(registrar_evento):
            registrar_evento(proposta, "Encerramento comercial antigo removido após avanço do pedido", usuario)

    aprovou_agora = bool(desejados.get("aprovado")) and not bool(anteriores.get("aprovado"))
    depois_concluida = proposta_concluida(proposta)
    nova_conclusao = depois_concluida and not antes_concluida
    if nova_conclusao and callable(registrar_evento):
        descricao = "Entregue — operação finalizada e disponível no Histórico"
        if proposta_faturamento_mensal(proposta):
            descricao += "; pagamento segue para Fechamento Recorrente"
        registrar_evento(proposta, descricao, usuario)

    return {
        "anteriores": anteriores,
        "mudancas": mudancas,
        "aprovou_agora": aprovou_agora,
        "reabriu_encerramento_comercial": reabriu_encerramento_comercial,
        "nova_conclusao": nova_conclusao,
    }
