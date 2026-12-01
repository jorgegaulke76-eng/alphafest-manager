"""HF167: rótulo conservador da saúde do backup, sem acesso a dados.

backup_ok é apenas um sinal do registro interno de backup, não comprova
integridade, destino independente nem restauração isolada.
"""
from __future__ import annotations
from collections.abc import Mapping


def estado_backup_saude_hf167(diagnostico: Mapping | None) -> dict[str, str]:
    if not isinstance(diagnostico, Mapping):
        return {"rotulo": "🟠 Sem diagnóstico", "descricao": "Não foi possível verificar o histórico de backup."}
    ok = diagnostico.get("backup_ok")
    idade = diagnostico.get("backup_idade_horas")
    if ok is True:
        return {
            "rotulo": "🟡 Registro recente",
            "descricao": "Há indicação de backup interno recente, mas integridade e restauração não foram comprovadas aqui.",
        }
    if ok is False:
        if isinstance(idade, (int, float)) and not isinstance(idade, bool) and idade >= 0:
            return {"rotulo": "🟠 Verificar", "descricao": "O registro interno de backup exige conferência. Não há recuperação comprovada."}
        return {"rotulo": "🟠 Sem registro confiável", "descricao": "Sem evidência suficiente de backup interno recente ou recuperável."}
    return {"rotulo": "🟠 Indisponível", "descricao": "Não há indicador válido para avaliar o backup interno."}
