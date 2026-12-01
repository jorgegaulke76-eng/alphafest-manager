"""HF150: prontidao estrutural do funil, apenas metadados agregados.

Nao declara conversao real nem restauracao de backups. Sem escrita, rede ou PII.
"""
from __future__ import annotations
from collections.abc import Mapping


CHAVES = (
    "total_identificadas", "propostas_classificaveis", "propostas_ambiguas",
    "aprovadas_nao_encerradas", "encerradas", "abertas_nao_aprovadas",
    "abertas_com_registro_envio", "abertas_sem_registro_envio",
    "numeros_duplicados", "registros_sem_numero", "registros_invalidos",
)


def avaliar_qualidade_funil_hf150(resumo: Mapping | None) -> dict:
    """Avalia invariantes e lacunas; nunca calcula taxa de conversao."""
    if not isinstance(resumo, Mapping) or any(
        not isinstance(resumo.get(k), int) or isinstance(resumo.get(k), bool)
        or resumo[k] < 0 for k in CHAVES
    ):
        return {"estado": "dados_insuficientes", "mensagem": "Resumo incompleto ou invalido.",
                "conferencias": 0, "taxa_conversao_disponivel": False}
    r = resumo
    consistente = (
        r["propostas_classificaveis"] + r["propostas_ambiguas"] == r["total_identificadas"]
        and r["aprovadas_nao_encerradas"] + r["encerradas"] + r["abertas_nao_aprovadas"]
        == r["propostas_classificaveis"]
        and r["abertas_com_registro_envio"] + r["abertas_sem_registro_envio"]
        == r["abertas_nao_aprovadas"]
        and r["propostas_ambiguas"] <= r["numeros_duplicados"]
    )
    conferencias = (r["propostas_ambiguas"] + r["registros_sem_numero"]
                    + r["registros_invalidos"])
    if not consistente:
        estado, mensagem = "dados_inconsistentes", "Contagens divergentes: conferir origem e classificacao."
    elif r["total_identificadas"] == 0:
        estado, mensagem = "sem_propostas_identificadas", "Nenhuma proposta identificada com numero valido."
    elif conferencias:
        estado, mensagem = "revisao_necessaria", "Ha registros que exigem conferencia manual."
    else:
        estado, mensagem = "sem_alertas_estruturais", "Sem inconsistencias estruturais detectadas nesta leitura."
    return {
        "estado": estado, "mensagem": mensagem, "conferencias": conferencias,
        "taxa_conversao_disponivel": False,
    }
