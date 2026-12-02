"""HF183: atribuicao conservadora de propostas a atendimentos, somente leitura."""
from collections import Counter, defaultdict
from collections.abc import Mapping


def mapa_atribuicao_hf183(atendimentos, propostas):
    """Somente IDs de atendimento unicos podem receber propostas.

    Numeros repetidos nao sao atribuidos para evitar contar a mesma
    proposta duas vezes. Propostas sem numero ficam na revisao manual.
    Nada e modificado, enviado ou salvo.
    """
    atendimentos = atendimentos or ()
    propostas = propostas or ()
    ids = Counter(
        str(a.get("id") if a.get("id") is not None else "").strip()
        for a in atendimentos if isinstance(a, Mapping)
    )
    ids.pop("", None)
    numeros = Counter(
        str(p.get("numero_proposta") if p.get("numero_proposta") is not None else "").strip()
        for p in propostas if isinstance(p, Mapping)
    )
    numeros.pop("", None)
    mapa = defaultdict(list)
    pendentes = Counter()
    for p in propostas:
        if not isinstance(p, Mapping):
            pendentes["registro_invalido"] += 1
            continue
        numero = str(p.get("numero_proposta") if p.get("numero_proposta") is not None else "").strip()
        aid = str(p.get("atendimento_id") if p.get("atendimento_id") is not None else "").strip()
        if not numero:
            pendentes["proposta_sem_numero"] += 1
        elif numeros[numero] > 1:
            pendentes["numero_repetido"] += 1
        elif not aid:
            pendentes["sem_atendimento"] += 1
        elif ids[aid] == 0:
            pendentes["atendimento_inexistente"] += 1
        elif ids[aid] > 1:
            pendentes["atendimento_repetido"] += 1
        else:
            mapa[aid].append(p)
    return {"mapa": dict(mapa), "pendentes": dict(pendentes),
            "total_pendentes": sum(pendentes.values())}
