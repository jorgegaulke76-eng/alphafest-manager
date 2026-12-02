"""HF175 — evitar DEFLATE redundante no ZIP de imagens já comprimidas.

Otimiza apenas o processamento de geração do ZIP; não modifica bytes de
imagens, HTML, qualidade, dimensões nem o comportamento de rede do site.
"""
from __future__ import annotations

import zipfile
from pathlib import PurePosixPath

FORMATOS_JA_COMPRIMIDOS = frozenset({".webp", ".jpg", ".jpeg", ".avif"})


def escrever_asset_zip_hf175(arquivo: zipfile.ZipFile, caminho: str, conteudo: bytes) -> None:
    """Escreve dados idênticos; não tenta recomprimir imagens pré-comprimidas."""
    if not isinstance(caminho, str) or not isinstance(conteudo, bytes):
        raise TypeError("Caminho e bytes de asset obrigatórios.")
    extensao = PurePosixPath(caminho).suffix.lower()
    metodo = (zipfile.ZIP_STORED if extensao in FORMATOS_JA_COMPRIMIDOS
              else zipfile.ZIP_DEFLATED)
    arquivo.writestr(caminho, conteudo, compress_type=metodo)
