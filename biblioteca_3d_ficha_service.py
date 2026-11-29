"""Sugestoes conservadoras para ficha de modelo 3D, sem servicos externos."""
import re
from biblioteca_3d_descricao_service import nome_do_modelo, sugerir_descricao_curta


def ficha_sugerida(nome_arquivo: str) -> dict[str, str]:
    nome = nome_do_modelo(nome_arquivo)
    if not nome:
        return {"nome": "", "subcategoria": "", "descricao_curta": "", "descricao_completa": "", "palavras_chave": ""}
    low = nome.casefold()
    termos = [x for x in re.split(r"[^\wÀ-ÿ]+", nome.lower()) if len(x) > 2]
    tags = list(dict.fromkeys(["impressão 3D", "personalizado"] + termos))[:10]
    subcategoria = "MODELOS 3D"
    if "chaveiro" in low:
        subcategoria = "CHAVEIROS 3D"
    elif "suporte" in low:
        subcategoria = "SUPORTES 3D"
    elif "organizador" in low:
        subcategoria = "ORGANIZADORES 3D"
    descricao = (
        f"{nome}. Produto sob encomenda para impressão 3D personalizada. "
        "Material, dimensões, cores, acabamento e prazo de produção devem ser confirmados no orçamento."
    )
    return {
        "nome": nome,
        "subcategoria": subcategoria,
        "descricao_curta": sugerir_descricao_curta(nome),
        "descricao_completa": descricao,
        "palavras_chave": ", ".join(tags),
    }


def aplicar_sugestoes(estado: dict, campos: dict[str, str], sugestoes: dict[str, str], prefixo: str) -> None:
    """Preenche campo vazio/automatico; nao altera informacao editada manualmente."""
    for campo, key in campos.items():
        valor = str(estado.get(key) or "")
        anterior = str(estado.get(prefixo + campo) or "")
        if not valor.strip() or (anterior and valor == anterior):
            novo = sugestoes.get(campo, "")
            if novo:
                estado[key] = novo
                estado[prefixo + campo] = novo
