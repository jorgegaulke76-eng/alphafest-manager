"""HF172 — relatório somente leitura do peso de um pacote ZIP público.

Usa exclusivamente metadados das entradas; não extrai arquivos, não executa
deploy e não informa nomes de clientes. Valores não são métricas de rede/CDN.
"""
from __future__ import annotations

import io
import zipfile
from collections import defaultdict

GRUPOS = ("imagens", "paginas_html", "pwa_e_estaticos", "metadados_pacote")


def _grupo(caminho: str) -> str:
    if caminho.startswith("assets/img/") or caminho.lower().endswith(
        (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".ico")
    ):
        return "imagens"
    if caminho.lower().endswith(".html"):
        return "paginas_html"
    if caminho in ("README-PRODUCAO.txt", "STATUS-PRODUCAO.json"):
        return "metadados_pacote"
    return "pwa_e_estaticos"


def relatorio_peso_zip_hf172(pacote_zip: bytes) -> dict:
    """Devolve apenas quantidades e pesos, sem listar conteúdo ou caminhos."""
    if not isinstance(pacote_zip, bytes) or not pacote_zip:
        raise ValueError("Pacote ZIP ausente ou inválido.")
    grupos = {g: {"arquivos": 0, "bytes_originais": 0, "bytes_zip": 0} for g in GRUPOS}
    with zipfile.ZipFile(io.BytesIO(pacote_zip)) as pacote:
        nomes = set()
        for entrada in pacote.infolist():
            if entrada.is_dir():
                continue
            nome = entrada.filename
            if nome in nomes:
                raise ValueError("ZIP possui nomes duplicados.")
            nomes.add(nome)
            g = grupos[_grupo(nome)]
            g["arquivos"] += 1
            g["bytes_originais"] += entrada.file_size
            g["bytes_zip"] += entrada.compress_size
    quantidade = sum(x["arquivos"] for x in grupos.values())
    original = sum(x["bytes_originais"] for x in grupos.values())
    comprimido = sum(x["bytes_zip"] for x in grupos.values())
    return {
        "quantidade_arquivos": quantidade,
        "bytes_originais": original,
        "bytes_comprimidos_entradas": comprimido,
        "bytes_zip_completo": len(pacote_zip),
        "grupos": grupos,
        "reducao_compressao_percentual": (
            round(100 * (1 - comprimido / original), 1) if original else 0.0
        ),
        "medicao_rede_real": False,
        "houve_deploy": False,
    }
