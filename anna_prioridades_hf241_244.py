"""HF241-HF244 — prioridades e atalhos seguros para a Agenda da Anna.

Somente leitura. Não altera pedidos, status, contatos ou banco.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from collections.abc import Iterable, Mapping


def _numero(valor) -> str:
    numero = str(valor or "").strip()
    if not numero or numero.upper() in {"—", "-", "SEM-NUMERO", "SEM-NÚMERO", "NONE", "NULL"}:
        return ""
    return numero if len(numero) <= 100 else ""


def numeros_unicos_hf241(historico: Iterable[dict] | None) -> frozenset[str]:
    """Somente IDs que aparecem exatamente uma vez no Histórico completo."""
    contagens = Counter(
        numero
        for p in historico or ()
        if isinstance(p, Mapping)
        if (numero := _numero(p.get("numero_proposta")))
    )
    return frozenset(n for n, quantidade in contagens.items() if quantidade == 1)


def _data(valor) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if not isinstance(valor, str):
        return None
    texto = valor.strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto[:10], fmt).date()
        except (TypeError, ValueError):
            continue
    return None


def fila_prazos_hf241(linhas: Iterable[dict] | None, hoje: date,
                       numeros_unicos: frozenset[str], *, limite: int = 20) -> list[dict]:
    """Conferência manual dos prazos vencidos/até dois dias, sem contatos privados."""
    if type(hoje) is not date:
        raise ValueError("Data da conferência inválida")
    saida: list[dict] = []
    vistos: set[str] = set()
    for linha in linhas or ():
        if not isinstance(linha, Mapping):
            continue
        numero = _numero(linha.get("numero_proposta"))
        if not numero or numero not in numeros_unicos or numero in vistos:
            continue
        entrega = _data(linha.get("data_entrega_obj")) or _data(linha.get("data_entrega"))
        if entrega is None:
            continue
        dias = (entrega - hoje).days
        if dias > 2:
            continue
        status = str(linha.get("status") or "")
        if dias < 0:
            prioridade = "Vencido"
            motivo = "Saída vencida" if "Pronto / aguardando" in status else (
                "Prazo informado vencido; aguarda aprovação" if "Aguardando aprovação" in status
                else "Prazo de entrega vencido; conferir etapa"
            )
        elif dias == 0:
            prioridade = "Hoje"
            motivo = "Saída prevista hoje" if "Pronto / aguardando" in status else (
                "Entrega prevista hoje; aprovação pendente" if "Aguardando aprovação" in status
                else "Entrega prevista hoje"
            )
        else:
            prioridade = "Próximos 2 dias"
            motivo = "Conferir preparação da saída"
        vistos.add(numero)
        saida.append({
            "numero_proposta": numero,
            "prioridade": prioridade,
            "prazo": entrega.strftime("%d/%m/%Y"),
            "motivo": motivo,
            "dias": dias,
        })
    saida.sort(key=lambda x: (x["dias"], x["numero_proposta"]))
    return saida[:max(0, min(int(limite), 100))]


def resumo_prioridades_hf242(totais: Mapping[str, int] | None, *,
                              novos: int, aguardando: int, retornos: int) -> list[dict]:
    """Tarefas sugeridas, sem afirmar execução e sem listar dados pessoais."""
    totais = totais or {}
    fontes = (
        ("Conferir datas de entrega vencidas", totais.get("Entregas vencidas", 0)),
        ("Conferir entregas previstas para hoje", totais.get("Entregas previstas hoje", 0)),
        ("Atender novos contatos", novos),
        ("Conferir retornos comerciais sugeridos", retornos),
        ("Preparar entregas dos próximos dois dias", totais.get("Entregas nos próximos 2 dias", 0)),
        ("Revisar atendimentos aguardando cliente", aguardando),
        ("Corrigir datas de entrega ausentes", totais.get("Sem data de entrega válida", 0)),
    )
    saida = [{"Conferência sugerida": acao, "Linhas / sinais": max(0, int(quantidade))}
             for acao, quantidade in fontes if int(quantidade) > 0]
    return saida or [{"Conferência sugerida": "Nenhum sinal prioritário nesta leitura; conferir a operação",
                      "Linhas / sinais": 0}]


def retornos_seguros_hf244(retornos: Iterable[dict] | None,
                            numeros_unicos: frozenset[str], *, limite: int = 20) -> list[dict]:
    """Somente propostas enviadas e já sinalizadas para retorno pelo serviço oficial."""
    saida = []
    vistos = set()
    limite = max(0, min(int(limite), 100))
    if not limite:
        return []
    for item in retornos or ():
        if not isinstance(item, Mapping) or item.get("nivel") == "aguardar":
            continue
        numero = _numero(item.get("numero_proposta"))
        if not numero or numero not in numeros_unicos or numero in vistos:
            continue
        vistos.add(numero)
        nivel = str(item.get("nivel") or "normal").lower()
        if nivel not in {"urgente", "alta", "normal"}:
            nivel = "normal"
        saida.append({
            "numero_proposta": numero,
            "nivel": nivel,
            "dias_sem_retorno": max(0, int(item.get("dias_sem_retorno") or 0)),
        })
        if len(saida) >= limite:
            break
    return saida
