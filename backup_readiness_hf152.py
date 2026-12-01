"""HF152 — preflight conservador para backup externo independente.

Não recebe chaves, não acessa dados operacionais e não inicia backups.
"""
from __future__ import annotations


def avaliar_prontidao_hf152(
    *, repositorio_privado: bool, main_protegida: bool,
    armazenamento_externo_independente: bool = False,
    restauracao_isolada_validada: bool = False,
) -> dict:
    """Nunca classifica uma cópia como recuperável apenas por existir uma rotina."""
    checks = {
        "repositorio_privado": repositorio_privado is True,
        "main_protegida": main_protegida is True,
        "armazenamento_externo_independente": armazenamento_externo_independente is True,
        "restauracao_isolada_validada": restauracao_isolada_validada is True,
    }
    bloqueios = [name for name, aprovado in checks.items() if not aprovado]
    return {
        "apto_a_avaliar_ativacao_hf86": (
            checks["repositorio_privado"] and checks["main_protegida"]
        ),
        "protecao_completa_comprovada": all(checks.values()),
        "bloqueios": bloqueios,
        "controles": checks,
        "backup_executado": False,
    }
