"""HF164: opções de cópia manual dos números válidos da consulta.

Mantém apenas o campo de número de proposta; jamais utiliza dados pessoais
ou dispara mensagens. Falha fechado quando a página é inconsistente.
"""
from __future__ import annotations
from exportacao_consulta_hf163 import NUMERO


def numeros_copiaveis_hf164(consulta: dict | None) -> list[str]:
    if not isinstance(consulta, dict):
        return []
    itens = consulta.get("registros")
    if not isinstance(itens, list) or len(itens) > 100:
        return []
    vistos = set()
    numeros = []
    for item in itens:
        if not isinstance(item, dict):
            return []
        numero = item.get("Proposta")
        if not isinstance(numero, str) or not NUMERO.fullmatch(numero):
            return []
        if numero not in vistos:
            vistos.add(numero)
            numeros.append(numero)
    return numeros
