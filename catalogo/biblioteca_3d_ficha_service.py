"""HF103: sugestoes comerciais locais e conservadoras para fichas 3D.

Nunca deduz preco, material, tamanho, licenca ou tempo de producao.
"""
import re
from catalogo.biblioteca_3d_descricao_service import nome_do_modelo, sugerir_descricao_curta

_PALAVRAS_TECNICAS = {"stl", "3mf", "obj", "gcode", "bgcode", "arquivo", "files", "file", "modelo", "model"}
_PREFIXOS_AUTORIA = (
    re.compile(r"^cats\s+3d\s+studio\s+", re.IGNORECASE),
)
_TIPOS = (
    ("chaveiro", "CHAVEIROS 3D"),
    ("suporte", "SUPORTES 3D"),
    ("organizador", "ORGANIZADORES 3D"),
    ("porta", "ORGANIZADORES 3D"),
    ("vaso", "VASOS 3D"),
    ("luminaria", "LUMINÁRIAS 3D"),
    ("luminária", "LUMINÁRIAS 3D"),
    ("miniatura", "MINIATURAS 3D"),
    ("busto", "BUSTOS 3D"),
    ("articulado", "ARTICULADOS 3D"),
    ("flexi", "ARTICULADOS 3D"),
)


def nome_comercial_sugerido(nome_arquivo: str) -> str:
    """Remove extensao, tokens tecnicos isolados e prefixo conhecido de autoria."""
    nome = nome_do_modelo(nome_arquivo)
    for padrao in _PREFIXOS_AUTORIA:
        nome = padrao.sub("", nome)
    partes = [p for p in nome.split() if p.casefold() not in _PALAVRAS_TECNICAS]
    return " ".join(partes).strip()[:110]


def _categoria(nome: str) -> str:
    tokens = {p for p in re.split(r"[^\wÀ-ÿ]+", nome.casefold()) if p}
    for palavra, categoria in _TIPOS:
        if palavra in tokens:
            return categoria
    return "MODELOS 3D"


def ficha_sugerida(nome_arquivo: str) -> dict[str, str]:
    nome = nome_comercial_sugerido(nome_arquivo)
    if not nome:
        return {"nome": "", "subcategoria": "", "descricao_curta": "", "descricao_completa": "", "palavras_chave": ""}
    categoria = _categoria(nome)
    termos = [x for x in re.split(r"[^\wÀ-ÿ]+", nome.lower()) if len(x) > 2]
    tags = list(dict.fromkeys(["impressão 3D", "personalizado"] + termos))[:10]
    descricao = (
        f"{nome}. Produto sob encomenda para impressão 3D personalizada. "
        "Material, dimensões, cores, acabamento e prazo de produção devem ser confirmados no orçamento."
    )
    return {
        "nome": nome,
        "subcategoria": categoria,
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
