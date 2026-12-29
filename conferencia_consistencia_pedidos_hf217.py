"""HF217 — conferência conservadora de contradições do Histórico.

Fonte Única: proposal_status.resumo_status/valor_bool/status_bool.
Somente leitura; não retorna números, nomes ou dados de clientes.
Os sinais são motivos de conferência HUMANA, não correções automáticas.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from propostas.proposal_status import resumo_status, status_bool, valor_bool

_ALIASES = (
    ("aprovado", "Aprovado"),
    ("pago", "Pago"),
    ("pronto", "Pronto"),
    ("entregue", "Entregue"),
)
_VALORES_CONHECIDOS = frozenset({
    "", "1", "true", "sim", "yes", "ok", "pago", "aprovado", "pronto",
    "entregue", "0", "false", "não", "nao", "no", "pendente",
})


def _alias_divergente(registro):
    for chave, legado in _ALIASES:
        if (chave in registro and legado in registro
                and registro[chave] is not None and registro[legado] is not None
                and valor_bool(registro[chave]) != valor_bool(registro[legado])):
            return True
    return False


def _marcador_ambiguo(registro):
    for chave, legado in _ALIASES:
        for nome in (chave, legado):
            valor = registro.get(nome)
            if isinstance(valor, str) and valor.strip().casefold() not in _VALORES_CONHECIDOS:
                return True
    return False


def conferencia_consistencia_hf217(historico):
    """Contagens agregadas sem alterar o histórico, com motivos sobrepostos."""
    status_por_numero = defaultdict(set)
    resultado = {
        "registros_avaliados": 0,
        "numeros_duplicados_com_status_divergentes": 0,
        "registros_com_alias_status_conflitante": 0,
        "registros_com_marcador_status_ambiguo": 0,
        "cancelados_com_progresso_operacional": 0,
        "entregues_sem_pronto_explicito": 0,
        "alertas_sobrepostos": True,
        "dados_alterados": False,
        "reconciliacao_automatica": False,
    }
    for registro in historico or ():
        if not isinstance(registro, Mapping):
            continue
        resultado["registros_avaliados"] += 1
        numero = str(registro.get("numero_proposta") or "").strip()
        if _alias_divergente(registro):
            resultado["registros_com_alias_status_conflitante"] += 1
        if _marcador_ambiguo(registro):
            resultado["registros_com_marcador_status_ambiguo"] += 1
        # Entregue => Pronto na Fonte Única; marker original pode estar ausente.
        if status_bool(registro, "entregue") and not status_bool(registro, "pronto"):
            resultado["entregues_sem_pronto_explicito"] += 1
        oficial = resumo_status(registro)
        if oficial["cancelado_cliente"] and (
                oficial["pago"] or oficial["pronto"] or oficial["entregue"]):
            resultado["cancelados_com_progresso_operacional"] += 1
        if numero:
            status_por_numero[numero].add((
                oficial["aprovado"], oficial["pago"], oficial["pronto"],
                oficial["entregue"], oficial["encerrada"], oficial["mensalista"],
            ))
    resultado["numeros_duplicados_com_status_divergentes"] = sum(
        len(variantes) > 1 for variantes in status_por_numero.values()
    )
    resultado["alertas_para_conferencia"] = sum(
        resultado[key] for key in (
            "numeros_duplicados_com_status_divergentes",
            "registros_com_alias_status_conflitante",
            "registros_com_marcador_status_ambiguo",
            "cancelados_com_progresso_operacional",
            "entregues_sem_pronto_explicito",
        )
    )
    return resultado
