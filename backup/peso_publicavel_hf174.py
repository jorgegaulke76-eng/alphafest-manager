"""HF174 — diagnostico de peso do conjunto realmente publicavel no Cloudflare.

Reutiliza o extrator oficial para que as categorias não divirjam das regras
do deploy. Só devolve contagens e bytes agregados; não executa publicação.
"""
from __future__ import annotations

from relatorio_peso_zip_hf172 import relatorio_peso_zip_hf172
from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico


def avaliar_peso_publicavel_hf174(pacote: bytes) -> dict:
    """Mede bytes em claro dos assets efetivamente elegíveis para publicação.

    Nota: isto não é tráfego, tamanho transferido pela CDN ou economia real.
    O pacote ZIP administrativo pode conter arquivos excluídos da publicação.
    """
    zip_info = relatorio_peso_zip_hf172(pacote)
    assets, modulos = extrair_pacote_publico(pacote)
    bytes_assets = sum(len(valor) for valor in assets.values())
    bytes_modulos = sum(len(valor) for valor in modulos.values())
    total = bytes_assets + bytes_modulos
    return {
        "arquivos_zip": zip_info["quantidade_arquivos"],
        "bytes_zip_completo": zip_info["bytes_zip_completo"],
        "arquivos_publicaveis": len(assets),
        "modulos_especiais": len(modulos),
        "bytes_assets_publicaveis": bytes_assets,
        "bytes_modulos_especiais": bytes_modulos,
        "bytes_publicaveis_total": total,
        "bytes_zip_originais": zip_info["bytes_originais"],
        "arquivos_nao_publicados": zip_info["quantidade_arquivos"] - len(assets) - len(modulos),
        "bytes_nao_publicados": max(0, zip_info["bytes_originais"] - total),
        "velocidade_mobile_medida": False,
        "economia_de_trafego_estimativa": False,
        "deploy_executado": False,
    }
