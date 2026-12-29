"""HF142: diagnostico conservador de protecao de dados do Manager.

Le apenas os metadados do indice de backups internos. Um backup registrado
nao e prova de restaurabilidade nem de existencia de copia externa.
"""
from __future__ import annotations

from datetime import datetime
from backup.backup_continuidade_hf85 import diagnosticar_backups


def situacao_protecao_hf142(config, indice, *, agora):
    diagnostico = diagnosticar_backups(config, indice, agora=agora, tolerancia_horas=36)
    estado = diagnostico["estado"]
    data = diagnostico.get("ultimo_backup_em")
    if estado == "atrasado":
        nivel = "error"
        mensagem = "Backup interno desatualizado. Verifique a rotina e crie uma copia atual antes de depender deste historico."
    elif estado == "agendamento_inativo":
        nivel = "warning"
        mensagem = "Rotina interna de backup desativada. Verifique a estrategia de recuperacao."
    elif estado == "recente_sem_restauracao_validada":
        # HF151: metadados recentes e uma assinatura armazenada nao
        # comprovam integridade. Ausencia de assinatura ou divergencia
        # de datas exige conferencia antes de tratar o registro como normal.
        motivos = diagnostico.get("motivos") or []
        divergencia = any(
            "diverge" in str(m).casefold()
            or "data futura" in str(m).casefold()
            or "ausente ou inválida" in str(m).casefold()
            for m in motivos
        )
        if not diagnostico.get("assinatura_registrada") or divergencia:
            nivel = "warning"
            mensagem = (
                "Backup interno recente com metadados incompletos ou divergentes. "
                "Conferir indice, configuracao e arquivo antes de confiar no registro."
            )
        else:
            nivel = "info"
            mensagem = "Backup interno recente registrado. A restauracao ainda nao foi comprovada."
    else:
        nivel = "warning"
        mensagem = "Nao ha evidencia suficiente de backup interno recente."
    return {
        "nivel": nivel,
        "mensagem": mensagem,
        "ultimo_backup_em": data,
        "horas_desde_ultimo_backup": diagnostico.get("horas_desde_ultimo_backup"),
        "restauracao_comprovada": False,
        "integridade_comprovada": False,
        "estado": estado,
    }
