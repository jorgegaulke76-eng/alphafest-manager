"""HF110: conferencia somente leitura da prontidao comercial dos modelos 3D.

Nao cria oportunidades ou leads e nao publica nem altera cadastros.
"""
from __future__ import annotations


def avaliar_modelo_3d(modelo: dict) -> dict:
    """Retorna verificacoes objetivas dos campos registrados."""
    model = modelo if isinstance(modelo, dict) else {}
    raw = model.get("catalogo_comercial") or {}
    comercial = raw if isinstance(raw, dict) else {}
    nome = str(model.get("nome") or "").strip()
    descricao = str(comercial.get("DescricaoCurta") or comercial.get("DescricaoCompleta") or model.get("descricao") or "").strip()
    preco = str(comercial.get("Preco") or "").strip()
    imagem = str(model.get("imagem_path") or "").strip()
    arquivo = str(model.get("arquivo_path") or "").strip()
    publica = bool(comercial.get("PublicarSite", False))
    pendencias = []
    if not nome:
        pendencias.append("nome")
    if not descricao:
        pendencias.append("descricao")
    if not arquivo:
        pendencias.append("arquivo 3D")
    if not imagem:
        pendencias.append("imagem")
    # Preco vazio nao impede atendimento sob consulta; sinalizar separadamente.
    if not preco:
        pendencias.append("preco a confirmar")
    return {
        "id": str(model.get("id") or ""),
        "nome": nome or "Sem nome",
        "subcategoria": str(comercial.get("Subcategoria") or "MODELOS 3D"),
        "publicar_site": publica,
        "preco_informado": bool(preco),
        "completo_para_conferencia": not pendencias,
        "pendencias": pendencias,
    }


def resumir_prontidao_3d(modelos) -> dict:
    itens = [avaliar_modelo_3d(m) for m in (modelos or []) if isinstance(m, dict)]
    return {
        "total": len(itens),
        "completos": sum(item["completo_para_conferencia"] for item in itens),
        "preco_pendente": sum(not item["preco_informado"] for item in itens),
        "indicados_publicacao": sum(item["publicar_site"] for item in itens),
        "itens": itens,
    }
