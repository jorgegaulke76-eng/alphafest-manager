"""HF109: pesquisa e filtros somente de leitura para o Catalogo 3D."""
from pathlib import Path
import unicodedata


def _normalizar(valor):
    texto = unicodedata.normalize("NFKD", str(valor or "").casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def _comercial(modelo):
    valor = (modelo or {}).get("catalogo_comercial") or {}
    return valor if isinstance(valor, dict) else {}


def opcoes_subcategorias(modelos):
    return sorted({
        str(_comercial(m).get("Subcategoria") or "MODELOS 3D").strip()
        for m in modelos if isinstance(m, dict)
    }, key=str.casefold)


def filtrar_acervo_3d(modelos, termo="", formato="Todos", subcategoria="Todas", publicacao="Todos"):
    """Preserva objetos/ordem de entrada; nunca escreve no modelo original."""
    resultado = []
    termos = [_normalizar(t) for t in str(termo or "").split() if t.strip()]
    for modelo in modelos or []:
        if not isinstance(modelo, dict):
            continue
        comercial = _comercial(modelo)
        categoria = str(comercial.get("Subcategoria") or "MODELOS 3D").strip()
        extensao = Path(str(modelo.get("arquivo_nome") or "")).suffix.lower().lstrip(".")
        if formato != "Todos" and extensao != str(formato).lower().lstrip("."):
            continue
        if subcategoria != "Todas" and categoria != subcategoria:
            continue
        publicado = bool(comercial.get("PublicarSite", False))
        if publicacao == "Publicar no site" and not publicado:
            continue
        if publicacao == "Nao publicar no site" and publicado:
            continue
        alvo = _normalizar(" ".join([
            str(modelo.get("nome") or ""),
            str(modelo.get("descricao") or ""),
            str(modelo.get("arquivo_nome") or ""),
            str(comercial.get("DescricaoCurta") or ""),
            str(comercial.get("DescricaoCompleta") or ""),
            str(comercial.get("PalavrasChave") or ""),
            str(comercial.get("Subcategoria") or ""),
        ]))
        if all(termo in alvo for termo in termos):
            resultado.append(modelo)
    return resultado


def opcoes_formatos(modelos):
    return sorted({
        Path(str(m.get("arquivo_nome") or "")).suffix.lower().lstrip(".")
        for m in modelos if isinstance(m, dict) and Path(str(m.get("arquivo_nome") or "")).suffix
    })
