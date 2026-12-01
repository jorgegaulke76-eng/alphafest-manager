"""HF166: alertas informativos derivados dos status oficiais da prévia.

Não altera dados, não infere resposta do cliente nem decide encerramento.
Conflitos potenciais exigem conferência humana no Histórico.
"""
from __future__ import annotations


def alertas_status_hf166(previa: dict | None) -> dict:
    if not isinstance(previa, dict) or previa.get("estado") != "encontrada":
        return {"conferir": False, "motivos": [], "status_confiavel": False}
    status = previa.get("indicadores")
    campos = ("aprovado", "pago", "pronto", "entregue", "encerrada", "concluida")
    if not isinstance(status, dict) or any(type(status.get(k)) is not bool for k in campos):
        return {"conferir": True, "motivos": ["Status incompleto. Confira no Histórico."],
                "status_confiavel": False}
    motivos = []
    if status["pronto"] and not status["aprovado"]:
        motivos.append("Produto pronto sem aprovação registrada.")
    if status["entregue"] and not status["aprovado"]:
        motivos.append("Entrega registrada sem aprovação.")
    if status["concluida"] and not (status["aprovado"] and status["entregue"]):
        motivos.append("Conclusão divergente de aprovação e entrega.")
    if status["encerrada"] and status["concluida"]:
        motivos.append("Encerramento comercial e conclusão operacional aparecem juntos.")
    return {"conferir": bool(motivos), "motivos": motivos,
            "status_confiavel": True}
