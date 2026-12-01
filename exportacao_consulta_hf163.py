"""HF163: exportacao textual da pagina comercial consultada, sem PII.

Nao procura contatos, nao inclui campos extras e nao altera dados.
Somente numeros de proposta com caracteres permitidos; rejeita entradas
ambíguas para evitar vazamento via celula, quebra de linha ou formula.
"""
from __future__ import annotations
import re

NUMERO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,79}\Z")
ROTULOS = {
    "cadastro": "Conferencia cadastral",
    "envio": "Conferir registro de envio",
    "urgente": "Retornos urgentes",
    "alta": "Retornos prioridade alta",
    "normal": "Retornos normais",
}


def exportar_pagina_hf163(categoria: str, consulta: dict | None) -> dict:
    """Retorna apenas texto e contagens; pode falhar fechado em entrada ruim."""
    if categoria not in ROTULOS or not isinstance(consulta, dict):
        return {"valido": False, "texto": "", "quantidade": 0}
    itens = consulta.get("registros")
    pagina = consulta.get("pagina")
    paginas = consulta.get("total_paginas")
    if (not isinstance(itens, list) or type(pagina) is not int
            or type(paginas) is not int or not (1 <= pagina <= paginas)
            or len(itens) > 100):
        return {"valido": False, "texto": "", "quantidade": 0}
    numeros = []
    encontrados = set()
    for item in itens:
        if not isinstance(item, dict):
            return {"valido": False, "texto": "", "quantidade": 0}
        numero = item.get("Proposta")
        if not isinstance(numero, str) or not NUMERO.fullmatch(numero):
            return {"valido": False, "texto": "", "quantidade": 0}
        if numero in encontrados:
            continue
        encontrados.add(numero)
        numeros.append(numero)
    if not numeros:
        return {"valido": False, "texto": "", "quantidade": 0}
    linhas = [
        "ALPHAFEST | PROPOSTAS PARA CONFERENCIA MANUAL",
        "Categoria: " + ROTULOS[categoria],
        "Pagina: " + str(pagina) + " de " + str(paginas),
        "Itens nesta pagina: " + str(len(numeros)),
        "",
        *numeros,
        "",
        "Consulte o Historico antes de qualquer acao.",
        "Esta lista nao comprova envio, resposta, interesse ou fechamento.",
        "Nenhum contato foi realizado automaticamente.",
    ]
    return {"valido": True, "texto": "\n".join(linhas) + "\n",
            "quantidade": len(numeros)}
