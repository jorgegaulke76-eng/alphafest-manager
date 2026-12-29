"""HF125: orientacoes de campos pendentes no editor 3D, somente leitura.

Reutiliza o diagnostico comercial existente e nao preenche nenhum campo.
"""
from catalogo.catalogo_3d_conferencia_comercial_hf122 import diagnosticar_fichas_3d


ORIENTACOES = {
    "Tempo não informado": "Tempo de impressão / Tempo médio de produção: confira antes de divulgar prazo.",
    "Descrição pendente": "Descrição curta / completa: informe como o produto será apresentado.",
    "Subcategoria não definida": "Subcategoria: confira a classificação do modelo.",
    "Sem imagem cadastrada": "Imagem: confira a miniatura ou escolha uma imagem no formulário.",
}


def orientacoes_editor_3d(modelo):
    """Gera avisos consultivos para uma única ficha, sem mutação."""
    ficha = diagnosticar_fichas_3d([modelo])
    if not ficha:
        return {"avisos": [], "preco_sob_consulta": False}
    dados = ficha[0]
    pendencias = str(dados.get("Pendências") or "").split("; ")
    avisos = [
        ORIENTACOES[item]
        for item in pendencias
        if item in ORIENTACOES
    ]
    return {
        "avisos": avisos,
        "preco_sob_consulta": dados.get("Preço") == "Sob consulta",
    }
