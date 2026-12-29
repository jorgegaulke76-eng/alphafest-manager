"""HF158: avalia declaracoes de politica de destino de backup, sem conectar-se.

Este componente NAO verifica a configuracao real do provedor e NAO recebe
endpoints, tokens, nomes de bucket ou credenciais. Falha fechado.
"""
from __future__ import annotations
from collections.abc import Mapping

REQUIRED = (
    "destino_fora_supabase_e_github",
    "acesso_privado",
    "criptografia_autenticada",
    "chave_recuperacao_offline",
    "retencao_configurada",
    "exclusao_acidental_protegida",
    "alerta_por_atraso",
    "teste_restauracao_isolado",
)


def avaliar_destino_hf158(politica: Mapping | None) -> dict:
    if not isinstance(politica, Mapping):
        return {"apto_para_revisao": False, "pendencias": list(REQUIRED),
                "dias_retencao": None, "destino_real_verificado": False,
                "backup_executado": False}
    checks = {k: politica.get(k) is True for k in REQUIRED}
    dias = politica.get("dias_retencao")
    # Um numero de dias positivo e necessario; o prazo real e decisao do gestor.
    prazo_valido = type(dias) is int and 1 <= dias <= 3650
    pendencias = [k for k, ok in checks.items() if not ok]
    if not prazo_valido:
        pendencias.append("dias_retencao_valido")
    return {
        "apto_para_revisao": not pendencias,
        "pendencias": pendencias,
        "dias_retencao": dias if prazo_valido else None,
        "destino_real_verificado": False,
        "backup_executado": False,
    }
