"""HF270 — indicadores comerciais conservadores para captação e custos.

Sem WhatsApp API, a primeira resposta só é medida quando alguém confirma
explicitamente o contato no Manager. O marco inicial é o cadastro do
atendimento (não o clique anônimo no site). Custo unitário preenchido
não equivale ao custo completo nem comprova margem de um pedido.
Nenhum dado é escrito por estas funções, exceto no registro manual explícito.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from statistics import median
from typing import Any, Mapping
from zoneinfo import ZoneInfo

FUSO_OPERACAO = ZoneInfo("America/Sao_Paulo")


def _data(valor: Any) -> datetime | None:
    if isinstance(valor, datetime):
        data = valor
    elif isinstance(valor, date):
        data = datetime(valor.year, valor.month, valor.day)
    else:
        texto = str(valor or "").strip()
        if not texto:
            return None
        data = None
        for formato in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
                        "%d/%m/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                data = datetime.strptime(texto, formato)
                break
            except ValueError:
                continue
        if data is None:
            try:
                data = datetime.fromisoformat(texto.replace("Z", "+00:00"))
            except ValueError:
                return None
    if data.tzinfo is not None:
        data = data.astimezone(FUSO_OPERACAO).replace(tzinfo=None)
    return data


def registrar_primeira_resposta_manual(
    atendimento: dict[str, Any], momento: str, canal: str
) -> bool:
    """Registra uma vez, somente após confirmação humana de contato realizado.

    Não envia mensagens, não altera etapa/cliente e não cria respostas
    retroativas a partir de registros de convite ou de envio de orçamento.
    """
    if (not isinstance(atendimento, dict)
            or not str(atendimento.get("id") or "").strip()
            or atendimento.get("primeira_resposta_em")
            or _data(momento) is None):
        return False
    atendimento["primeira_resposta_em"] = str(momento)
    atendimento["primeira_resposta_canal"] = str(canal or "Não informado").strip()[:60]
    atendimento["primeira_resposta_confirmada"] = True
    return True


def resumo_primeira_resposta(atendimentos: Any) -> dict[str, Any]:
    """Tempo do registro inicial ao primeiro contato confirmado manualmente.

    Desconsidera registros com ID ambíguo e cronologia inválida.
    Os tempos nunca são deduzidos de abertura do WhatsApp ou proposta enviada.
    """
    itens = [a for a in (atendimentos or []) if isinstance(a, Mapping)]
    ids = Counter(str(a.get("id") or "").strip() for a in itens
                  if str(a.get("id") or "").strip())
    sem_id = sum(not str(a.get("id") or "").strip() for a in itens)
    ambiguos = {ident for ident, n in ids.items() if n != 1}
    amostras = []
    sem_registro = datas_invalidas = 0
    for a in itens:
        chave = str(a.get("id") or "").strip()
        if not chave or chave in ambiguos:
            continue
        inicio = _data(a.get("criado_em"))
        if a.get("primeira_resposta_confirmada") is not True or not a.get("primeira_resposta_em"):
            sem_registro += 1
            continue
        fim = _data(a.get("primeira_resposta_em"))
        if not inicio or not fim or fim < inicio:
            datas_invalidas += 1
            continue
        amostras.append(round((fim - inicio).total_seconds() / 60, 2))
    return {
        "atendimentos": len(itens),
        "ids_ambiguos": len(ambiguos),
        "sem_id": sem_id,
        "respostas_confirmadas": len(amostras),
        "sem_registro": sem_registro,
        "datas_invalidas": datas_invalidas,
        "mediana_minutos": round(median(amostras), 1) if amostras else None,
    }


def _decimal(valor: Any) -> Decimal | None:
    if isinstance(valor, bool) or valor is None:
        return None
    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if not texto:
        return None
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        numero = Decimal(texto)
    except InvalidOperation:
        return None
    return numero if numero.is_finite() else None


def cobertura_custos_catalogo(catalogo: Any) -> dict[str, int]:
    """Conta custos explicitamente preenchidos; não calcula margem fictícia."""
    produtos = [p for p in (catalogo or []) if isinstance(p, Mapping)
                and p.get("Ativo", True) is True]
    sem_custo = com_custo = preco_sem_custo = 0
    for p in produtos:
        custo = _decimal(p.get("Custo"))
        preco = _decimal(p.get("Preco"))
        if custo is None or custo <= 0:
            sem_custo += 1
            if preco is not None and preco > 0:
                preco_sem_custo += 1
        else:
            com_custo += 1
    return {
        "produtos_ativos": len(produtos),
        "com_custo_cadastrado": com_custo,
        "sem_custo_valido": sem_custo,
        "com_preco_sem_custo": preco_sem_custo,
    }
