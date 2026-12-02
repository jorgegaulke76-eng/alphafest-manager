"""HF185: isola propostas com numero oficial unico, sem alterar o Historico."""
from collections import Counter
from collections.abc import Mapping


def filtrar_propostas_unicas_hf185(historico):
    """Retorna propostas seguras e contagens agregadas, sem dados de clientes."""
    registros = historico or ()
    contagens = Counter(
        str(item.get("numero_proposta") if item.get("numero_proposta") is not None else "").strip()
        for item in registros if isinstance(item, Mapping)
    )
    contagens.pop("", None)
    unicas = []
    sem_numero = invalidos = repetidos = 0
    for item in registros:
        if not isinstance(item, Mapping):
            invalidos += 1
            continue
        numero = str(item.get("numero_proposta") if item.get("numero_proposta") is not None else "").strip()
        if not numero:
            sem_numero += 1
        elif contagens[numero] > 1:
            repetidos += 1
        else:
            unicas.append(item)
    return {"propostas": unicas, "numeros_ambiguos": sum(qtd > 1 for qtd in contagens.values()),
            "registros_repetidos": repetidos, "sem_numero": sem_numero,
            "invalidos": invalidos}
