"""HF189: panorama seguro de pedidos, pagamentos e entregas.

Somente contagens agregadas dos estados oficiais; nenhuma mudanca em propostas.
Nao considera entregue sem pagamento prova de divida (pode haver acerto externo).
"""
from collections import Counter
from collections.abc import Mapping

from propostas.proposal_status import resumo_status


def conferencia_pedidos_hf189(historico):
    """Diagnostico conservador sobre numeros de proposta unicos na base inteira."""
    itens = historico or ()
    numeros = Counter(
        str(p.get("numero_proposta") if p.get("numero_proposta") is not None else "").strip()
        for p in itens if isinstance(p, Mapping)
    )
    numeros.pop("", None)
    resumo = {
        "propostas_confiaveis": 0,
        "numeros_duplicados": sum(1 for qtd in numeros.values() if qtd > 1),
        "registros_duplicados": 0,
        "sem_numero": 0,
        "invalidos": 0,
        "aprovados_aguardando_entrega": 0,
        "prontos_aguardando_entrega": 0,
        "entregues_pagamento_nao_registrado": 0,
        "entregues_sem_aprovacao": 0,
        "prontos_sem_aprovacao": 0,
        "pagos_sem_aprovacao": 0,
    }
    for proposta in itens:
        if not isinstance(proposta, Mapping):
            resumo["invalidos"] += 1
            continue
        numero = str(proposta.get("numero_proposta") if proposta.get("numero_proposta") is not None else "").strip()
        if not numero:
            resumo["sem_numero"] += 1
            continue
        if numeros[numero] > 1:
            resumo["registros_duplicados"] += 1
            continue
        resumo["propostas_confiaveis"] += 1
        estado = resumo_status(proposta)
        if estado["encerrada"]:
            continue
        aprovado, pago = bool(estado["aprovado"]), bool(estado["pago"])
        pronto, entregue = bool(estado["pronto"]), bool(estado["entregue"])
        if entregue and not aprovado:
            resumo["entregues_sem_aprovacao"] += 1
        if pronto and not aprovado:
            resumo["prontos_sem_aprovacao"] += 1
        if pago and not aprovado:
            resumo["pagos_sem_aprovacao"] += 1
        if aprovado and not entregue:
            resumo["aprovados_aguardando_entrega"] += 1
            if pronto:
                resumo["prontos_aguardando_entrega"] += 1
        if entregue and aprovado and not pago and not estado["mensalista"]:
            resumo["entregues_pagamento_nao_registrado"] += 1
    resumo["pendencias_estruturais"] = (
        resumo["numeros_duplicados"] + resumo["sem_numero"] + resumo["invalidos"]
        + resumo["entregues_sem_aprovacao"] + resumo["prontos_sem_aprovacao"]
        + resumo["pagos_sem_aprovacao"]
    )
    return resumo
