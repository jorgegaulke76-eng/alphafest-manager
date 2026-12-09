"""Fichas de custo piloto e baixa de materiais por pedido."""

from decimal import Decimal, ROUND_HALF_UP
from math import isfinite

from consumo_estoque_engine import reservado_ativo_material, total_reservado_ativo
from qualidade_comercial_hf270 import _decimal
from proposal_status import resumo_status


PILOTOS = {
    "bubble": {
        "titulo": "Balão Bubble personalizado",
        "catalogo": "BUBBLE 55 cm COM BASE DE BALÕES",
        "briefing": "Nome ou frase, tema, cores, quantidade e data desejada.",
    },
    "caneca": {
        "titulo": "Caneca de porcelana com logo",
        "catalogo": "CANECA PORCELANA PERSONALIZADA",
        "briefing": "Quantidade, logotipo, posição da arte, embalagem e data desejada.",
    },
}
CUSTOS = {"materiais": "Materiais", "embalagem": "Embalagem", "mao_obra": "Mão de obra", "producao": "Produção"}


def acao_na_ficha(perfil, nome, aba, acao):
    """Segue o acesso operacional antigo quando a aba não tem ações configuradas."""
    if aba not in (perfil.get("abas") or []):
        return False
    acoes = (perfil.get("acoes") or {}).get(aba)
    if acoes is not None:
        return acao in acoes
    return str(nome or "").strip().casefold() in {"anna", "jorge"}


def apurar_custo(ficha, preco):
    preco = _decimal(preco)
    valores = [_decimal(ficha.get(campo)) for campo in CUSTOS]
    if any(valor is None or valor < 0 for valor in valores):
        return None, None, None
    custo = sum(valores, Decimal(0))
    if preco is None or preco < Decimal("0.01"):
        return custo, None, None
    margem = preco - custo
    percentual = (margem / preco * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return custo, margem, percentual


def baixa_liberada(proposta):
    estado = resumo_status(proposta)
    return bool(estado["aprovado"] and estado["pago"] and not estado["encerrada"])


def baixas_do_pedido(numero, consumos, movimentos):
    origens = {numero, f"ficha:{numero}"}
    origens.update(str(c["id"]) for c in consumos
                   if c.get("id") and str(c.get("numero_proposta") or "").strip() == numero)
    estornados = {str(m["estorno_de"]) for m in movimentos if m.get("estorno_de")}
    return [m for m in movimentos
            if m.get("origem_tipo") == "Pedido" and (_decimal(m.get("delta")) or 0) < 0
            and (str(m.get("numero_proposta") or "").strip() == numero or str(m.get("origem_id")) in origens)
            and str(m.get("id")) not in estornados]


def planejar_baixa(proposta, estoque, consumos, quantidades, consumo_ativo, saldo_material):
    """Confere o lote inteiro antes de criar qualquer movimento."""
    if not baixa_liberada(proposta):
        raise ValueError("A baixa fica disponível após salvar Aprovado e Pago no pedido.")
    movimentos = estoque["movimentacoes"]
    numero = str(proposta["numero_proposta"]).strip()
    if baixas_do_pedido(numero, consumos, movimentos):
        raise ValueError("Já existe baixa registrada para este pedido. Confira os movimentos na ficha.")
    if not quantidades:
        raise ValueError("Informe a quantidade usada de pelo menos um material.")

    materiais = {str(m.get("id")): m for m in estoque["materiais"] if m.get("ativo", True)}
    linhas = []
    for mid, quantidade in quantidades.items():
        if mid not in materiais:
            raise ValueError("Um dos materiais saiu do estoque ativo. Revise a ficha.")
        if not isfinite(quantidade) or quantidade <= 0:
            raise ValueError("Informe somente quantidades positivas.")
        reservado = reservado_ativo_material(consumos, movimentos, mid)
        do_pedido = total_reservado_ativo(consumo_ativo, mid, movimentos) if consumo_ativo else 0
        livre = round(saldo_material(estoque, mid) - max(0.0, reservado - do_pedido), 6)
        material = materiais[mid]
        if quantidade > livre:
            raise ValueError(f"Saldo disponível insuficiente para {material['nome']} ({max(0.0, livre):g} {material.get('unidade', '')}).")
        linhas.append((material, quantidade))
    return linhas
