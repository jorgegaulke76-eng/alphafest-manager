"""HF136: acoes de correcao explicitas na Central 3D, somente leitura.

Diagnosticos auxiliares; nao altera produtos nem interpreta preco sob consulta como erro.
"""
from __future__ import annotations

ACOES_SINCRONIZACAO = {
    "Revisar duplicidade": "Conferir vinculos duplicados no catalogo oficial",
    "Sem vinculo oficial": "Verificar cadastro e vinculo ao catalogo oficial",
    "Sem origem privada para atualizar": "Conferir imagem de origem antes de sincronizar",
    "Pendente de sincronizacao HF120": "Conferir sincronizacao e selo HF120 no catalogo",
}

def acoes_pendentes_3d(linha):
    """Resume o que falta na fotografia atual, sem prescrever salvamento automatico."""
    if not isinstance(linha, dict):
        return "Registro invalido: conferir manualmente"
    acoes = []
    estado = str(linha.get("Sincronização") or "").strip()
    if estado and estado != "Selo HF120 registrado":
        acoes.append(ACOES_SINCRONIZACAO.get(estado, "Conferir situacao de sincronizacao"))
    detalhes = str(linha.get("Detalhes") or "")
    if linha.get("Ficha comercial") == "Revisar ficha":
        for item in detalhes.split(";"):
            item = item.strip()
            if item and item not in ("Nenhuma", "Preço sob consulta") and item not in acoes:
                acoes.append(item)
        if not any(item not in ACOES_SINCRONIZACAO.values() for item in acoes):
            acoes.append("Conferir campos obrigatorios da ficha comercial")
    return "; ".join(acoes) if acoes else "Sem pendencias obrigatorias"


def adicionar_acoes_pendentes_3d(linhas):
    """Enriquece copias na ordem recebida e mantem todos os campos originais."""
    return [
        {**linha, "O que falta corrigir HF136": acoes_pendentes_3d(linha)}
        for linha in (linhas or []) if isinstance(linha, dict)
    ]
