"""HF162: diagnóstico de contrato de permissões e atividade por metadados.

Sem acesso a rede, sem alterar registros e sem inferir teste ponta a ponta
somente de contagens. Recebe observações verificadas por consulta externa.
"""
from __future__ import annotations
from collections.abc import Mapping


def diagnostico_operacional_hf162(evidencias: Mapping | None) -> dict:
    if not isinstance(evidencias, Mapping):
        return {"estado": "nao_verificado", "alertas": ["metadados_ausentes"],
                "teste_ponta_a_ponta": False}
    esperados = {
        "app_rls": True,
        "metrics_rls": True,
        "app_auth_select": True,
        "app_anon_select": False,
        "metrics_anon_insert": True,
        "metrics_auth_insert": True,
        "metrics_anon_select": False,
        "metrics_auth_select": False,
        "app_auth_truncate": False,
        "metrics_anon_truncate": False,
        "metrics_auth_truncate": False,
    }
    alertas = [k for k, expected in esperados.items()
               if type(evidencias.get(k)) is not bool or evidencias[k] != expected]
    for k in ("documents", "metrics_events"):
        v = evidencias.get(k)
        if type(v) is not int or v < 0:
            alertas.append(k + "_invalido")
    return {"estado": "atencao" if alertas else "contrato_de_acesso_conferido",
            "alertas": alertas, "teste_ponta_a_ponta": False,
            "gravacao_real_testada": False}
