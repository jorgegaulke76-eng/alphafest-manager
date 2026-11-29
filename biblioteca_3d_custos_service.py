"""HF106: simulador deterministico de custo e preco de impressao 3D.

Sem leituras ficticias do STL/3MF, sem banco e sem alteracao de cadastros.
Informe dados medidos no fatiador e custos reais da operacao.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


class Calculo3DError(ValueError):
    """Valor ausente ou invalido para a simulacao."""


def _decimal(valor, nome: str) -> Decimal:
    if isinstance(valor, bool) or valor is None:
        raise Calculo3DError(f"Informe {nome}.")
    texto = str(valor).strip()
    if not texto:
        raise Calculo3DError(f"Informe {nome}.")
    if "," in texto and "." in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif "," in texto:
        texto = texto.replace(",", ".")
    try:
        numero = Decimal(texto)
    except InvalidOperation as exc:
        raise Calculo3DError(f"{nome} invalido.") from exc
    if not numero.is_finite() or numero < 0:
        raise Calculo3DError(f"{nome} deve ser finito e nao negativo.")
    return numero


def _centavos(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def simular_custo_3d(
    *, peso_gramas, custo_filamento_kg, horas_impressao,
    potencia_media_watts, tarifa_kwh, custo_maquina_hora,
    minutos_mao_obra, custo_mao_obra_hora,
    consumiveis=0, outros_custos=0, perdas_percentual=0,
    margem_percentual=0,
) -> dict:
    """Retorna custos em BRL e preco alvo conforme margem sobre preco de venda.

    peso e duracao devem vir do fatiador; potencia e tarifa de fontes medidas.
    Margem de 20% significa preco = custo / (1 - 0.20), nao markup.
    A funcao nao consulta nem atualiza produtos.
    """
    peso = _decimal(peso_gramas, "peso em gramas")
    filamento_kg = _decimal(custo_filamento_kg, "custo do filamento por kg")
    horas = _decimal(horas_impressao, "horas de impressao")
    watts = _decimal(potencia_media_watts, "potencia media em watts")
    tarifa = _decimal(tarifa_kwh, "tarifa por kWh")
    maquina_hora = _decimal(custo_maquina_hora, "custo da maquina por hora")
    minutos = _decimal(minutos_mao_obra, "minutos de mao de obra")
    mao_hora = _decimal(custo_mao_obra_hora, "custo da mao de obra por hora")
    consumiveis = _decimal(consumiveis, "consumiveis")
    outros = _decimal(outros_custos, "outros custos")
    perdas = _decimal(perdas_percentual, "percentual de perdas")
    margem = _decimal(margem_percentual, "margem percentual")
    if perdas >= 100 or margem >= 100:
        raise Calculo3DError("Perdas e margem devem ser inferiores a 100%.")
    custo_filamento = peso / Decimal("1000") * filamento_kg
    custo_energia = horas * watts / Decimal("1000") * tarifa
    custo_maquina = horas * maquina_hora
    custo_mao_obra = minutos / Decimal("60") * mao_hora
    subtotal = custo_filamento + custo_energia + custo_maquina + custo_mao_obra + consumiveis + outros
    custo_total = subtotal / (Decimal("1") - perdas / Decimal("100"))
    preco_sugerido = custo_total / (Decimal("1") - margem / Decimal("100"))
    return {
        "moeda": "BRL",
        "custo_filamento": _centavos(custo_filamento),
        "custo_energia": _centavos(custo_energia),
        "custo_maquina": _centavos(custo_maquina),
        "custo_mao_obra": _centavos(custo_mao_obra),
        "custo_consumiveis": _centavos(consumiveis),
        "outros_custos": _centavos(outros),
        "custo_total": _centavos(custo_total),
        "preco_sugerido": _centavos(preco_sugerido),
        "estimativa": True,
        "salvo_em_catalogo": False,
    }
