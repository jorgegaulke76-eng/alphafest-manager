"""HF140: preparar navegacao segura do painel de prioridades ao filtro existente."""

from catalogo.catalogo_3d_prioridades_hf139 import prioridades_subcategorias_hf139


def subcategorias_prioritarias_hf140(resumo):
    """Usa apenas grupos pendentes ja conferidos pelo diagnostico HF139."""
    return [str(item["Subcategoria"]) for item in prioridades_subcategorias_hf139(resumo)]


def aplicar_foco_subcategoria_hf140(estado, subcategoria, resumo):
    """Configura apenas filtros da interface, sem modificar fichas ou salvar."""
    validas = subcategorias_prioritarias_hf140(resumo)
    if not subcategoria or subcategoria not in validas:
        return False
    estado["hf132_subcategoria_pendencias"] = subcategoria
    estado["hf123_filtro_pendencias"] = "Todas"
    estado["hf123_busca_pendencias"] = ""
    estado["hf129_apenas_fichas_incompletas"] = False
    estado["_biblioteca3d_retornar_central_hf133"] = True
    return True
