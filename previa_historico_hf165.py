"""HF165 — consulta segura e somente leitura de proposta selecionada.

Usa fonte unica de status e nunca devolve nomes, telefone, valores ou mensagens.
Números repetidos são ambiguos e nunca escolhem uma ficha arbitrariamente.
"""
from __future__ import annotations

from propostas.proposal_status import resumo_status
from exportacao_consulta_hf163 import NUMERO


def previa_proposta_hf165(numero: str, historico: list | None) -> dict:
    if not isinstance(numero, str) or not NUMERO.fullmatch(numero):
        return {"estado": "numero_invalido", "indicadores": {}}
    if not isinstance(historico, list):
        return {"estado": "historico_indisponivel", "indicadores": {}}
    achados = [
        item for item in historico
        if isinstance(item, dict)
        and str(item.get("numero_proposta") or "").strip() == numero
    ]
    if not achados:
        return {"estado": "nao_encontrada", "indicadores": {}}
    if len(achados) != 1:
        return {"estado": "numero_duplicado", "indicadores": {}}
    status = resumo_status(achados[0])
    campos = ("aprovado", "pago", "pronto", "entregue", "encerrada", "concluida")
    return {
        "estado": "encontrada",
        "indicadores": {chave: bool(status[chave]) for chave in campos},
    }
