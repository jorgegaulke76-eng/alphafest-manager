"""HF172 — relatório somente leitura do peso de um pacote ZIP público.

Usa exclusivamente metadados das entradas; não extrai arquivos, não executa
deploy e não informa nomes de clientes. Valores não são métricas de rede/CDN.
"""
from __future__ import annotations

import io
import zipfile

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


def relatorio_entradas_hf172(entradas, *, tamanho_zip: int | None = None) -> dict:
    """Totaliza entradas ZipInfo. Não inclui dados que ainda não foram gravados."""
    grupos = {g: {"arquivos": 0, "bytes_originais": 0, "bytes_zip": 0} for g in GRUPOS}
    nomes = set()
    for entrada in entradas:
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
    # HF173: orientar a inspeção pelo peso comprimido, sem inferir economia
    # possível ou expor nomes dos arquivos.
    prioridades = [
        {
            "grupo": nome,
            "bytes_zip": valores["bytes_zip"],
            "participacao_zip_percentual": (
                round(100 * valores["bytes_zip"] / comprimido, 1)
                if comprimido else 0.0
            ),
            "arquivos": valores["arquivos"],
        }
        for nome, valores in grupos.items()
        if valores["arquivos"] > 0
    ]
    prioridades.sort(key=lambda item: (-item["bytes_zip"], item["grupo"]))
    return {
        "hf173_prioridades_analise": prioridades,
        "hf173_criterio": "peso_comprimido_das_entradas",
        "hf173_economia_estimativa": False,
        "quantidade_arquivos": quantidade,
        "bytes_originais": original,
        "bytes_comprimidos_entradas": comprimido,
        "bytes_zip_completo": tamanho_zip,
        "grupos": grupos,
        "reducao_compressao_percentual": (
            round(100 * (1 - comprimido / original), 1) if original else 0.0
        ),
        "medicao_rede_real": False,
        "houve_deploy": False,
    }


def relatorio_peso_zip_hf172(pacote_zip: bytes) -> dict:
    """Relatório final de todo ZIP, incluindo metadados e overhead do contêiner."""
    if not isinstance(pacote_zip, bytes) or not pacote_zip:
        raise ValueError("Pacote ZIP ausente ou inválido.")
    with zipfile.ZipFile(io.BytesIO(pacote_zip)) as pacote:
        return relatorio_entradas_hf172(
            pacote.infolist(), tamanho_zip=len(pacote_zip)
        )
