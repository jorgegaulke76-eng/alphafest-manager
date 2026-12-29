"""HF148: leitura conservadora da jornada de propostas.

Nao cria vendas, nao altera registros nem expõe dados pessoais.
Aprovacao nao equivale a pagamento e envio nao equivale a contato comprovado.
"""
from __future__ import annotations
from typing import Any
from propostas.proposal_status import resumo_status, valor_bool


def diagnostico_funil_hf148(historico: list[dict[str, Any]] | None) -> dict[str, int]:
    """Sinais nao excludentes e contagem segura por numero de proposta."""
    unicas = {}
    numeros_ambiguos = set()
    duplicados = 0
    sem_numero = 0
    invalidos = 0
    for item in historico or []:
        if not isinstance(item, dict):
            invalidos += 1
            continue
        numero = str(item.get("numero_proposta") or "").strip()
        if not numero:
            sem_numero += 1
            continue
        if numero in unicas:
            # HF149: manter o numero para o total de identificadas, mas impedir
            # que a primeira ficha ganhe arbitrariamente em indicadores de status.
            duplicados += 1
            numeros_ambiguos.add(numero)
            continue
        unicas[numero] = item

    aprovadas = encerradas = abertas = enviadas_abertas = sem_registro_envio = 0
    for numero, proposta in unicas.items():
        if numero in numeros_ambiguos:
            continue
        estado = resumo_status(proposta)
        if estado["encerrada"]:
            encerradas += 1
        elif estado["aprovado"]:
            aprovadas += 1
        else:
            abertas += 1
            if valor_bool(proposta.get("enviado")):
                enviadas_abertas += 1
            else:
                sem_registro_envio += 1

    return {
        "total_identificadas": len(unicas),
        "propostas_classificaveis": len(unicas) - len(numeros_ambiguos),
        "propostas_ambiguas": len(numeros_ambiguos),
        "aprovadas_nao_encerradas": aprovadas,
        "encerradas": encerradas,
        "abertas_nao_aprovadas": abertas,
        "abertas_com_registro_envio": enviadas_abertas,
        "abertas_sem_registro_envio": sem_registro_envio,
        "numeros_duplicados": duplicados,
        "registros_sem_numero": sem_numero,
        "registros_invalidos": invalidos,
    }
