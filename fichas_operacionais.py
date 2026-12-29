"""Fichas de custo piloto e baixa de materiais por pedido."""

from decimal import Decimal, ROUND_HALF_UP

from qualidade_comercial_hf270 import _decimal
from propostas.proposal_status import resumo_status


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


def registrar_baixa_automatica(proposta, *, momento, usuario):
    """Grava a baixa na própria proposta, junto dos status oficiais."""
    if not baixa_liberada(proposta) or proposta.get("baixa_ficha_materiais"):
        return False
    proposta["baixa_ficha_materiais"] = {"em": momento, "por": usuario}
    return True
