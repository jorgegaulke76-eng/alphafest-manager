"""HF135: resumo consultivo do progresso da revisao do Catalogo 3D.

Conta registros visiveis ou o catalogo completo, conforme a lista informada.
Uma ficha comercial completa nao e necessariamente um produto conferido:
a sincronizacao tambem precisa estar regularizada.
Nenhuma mutacao, gravacao ou alteracao de arquivos.
"""

def progresso_revisao_3d(linhas):
    registros = [linha for linha in (linhas or []) if isinstance(linha, dict)]
    total = len(registros)
    conferidos = sum(
        linha.get("Prioridade") == "Sem pendencia obrigatoria"
        for linha in registros
    )
    pendentes = total - conferidos
    percentual = round(100 * conferidos / total, 1) if total else 0.0
    return {
        "Total de produtos": total,
        "Conferidos": conferidos,
        "Pendentes": pendentes,
        "Progresso (%)": percentual,
    }
