"""HF176 — comparação reproduzível de ZIP antigo x HF175.

Executa somente em memória com payload sintético já compactado. Não usa
o catálogo de produção, rede, arquivos de clientes ou Cloudflare.
"""
from __future__ import annotations

import io
import json
import random
import statistics
import time
import zipfile
import sys
import zlib
from pathlib import Path

# Executado como script (python backup/benchmark_zip_hf176.py), o Python
# põe backup/ no sys.path, não a raiz onde vive zip_assets_hf175.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from zip_assets_hf175 import escrever_asset_zip_hf175


def entradas_sinteticas_hf176(*, numero: int = 6, tamanho_bruto: int = 512 * 1024) -> list[tuple[str, bytes]]:
    if type(numero) is not int or not 1 <= numero <= 30:
        raise ValueError("Número de imagens inválido.")
    if type(tamanho_bruto) is not int or not 1024 <= tamanho_bruto <= 2 * 1024 * 1024:
        raise ValueError("Tamanho da amostra inválido.")
    aleatorio = random.Random(176)
    resultado = []
    for indice in range(numero):
        # Payload binário sintético, comprimido uma vez para simular o perfil
        # de dados pouco compressíveis. NÃO é uma imagem WebP/JPEG válida.
        dados = zlib.compress(aleatorio.randbytes(tamanho_bruto), level=6)
        extensao = (".webp", ".jpg", ".avif")[indice % 3]
        resultado.append((f"assets/img/{indice:024x}{extensao}", dados))
    resultado.append(("index.html", b"<html><body>AlphaFest teste HF176</body></html>" * 60))
    return resultado


def _gerar_zip(entradas: list[tuple[str, bytes]], *, otimizado: bool) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as arquivo:
        for caminho, dados in entradas:
            if otimizado:
                escrever_asset_zip_hf175(arquivo, caminho, dados)
            else:
                arquivo.writestr(caminho, dados)
    return buffer.getvalue()


def comparar_zip_hf176(*, repeticoes: int = 3, numero: int = 6,
                       tamanho_bruto: int = 512 * 1024) -> dict:
    if type(repeticoes) is not int or not 1 <= repeticoes <= 10:
        raise ValueError("Repetições inválidas.")
    entradas = entradas_sinteticas_hf176(numero=numero, tamanho_bruto=tamanho_bruto)
    tempos = {"antes": [], "depois": []}
    tamanhos = {}
    for rodada in range(repeticoes):
        ordem = ("antes", "depois") if rodada % 2 == 0 else ("depois", "antes")
        for variante in ordem:
            inicio = time.perf_counter()
            dados_zip = _gerar_zip(entradas, otimizado=(variante == "depois"))
            duracao = time.perf_counter() - inicio
            tempos[variante].append(duracao)
            tamanhos[variante] = len(dados_zip)
            with zipfile.ZipFile(io.BytesIO(dados_zip)) as z:
                if z.testzip() is not None or set(z.namelist()) != {k for k, _ in entradas}:
                    raise AssertionError("ZIP de teste inválido.")
                for caminho, conteudo in entradas:
                    if z.read(caminho) != conteudo:
                        raise AssertionError("Bytes de asset alterados.")
    antes = statistics.median(tempos["antes"])
    depois = statistics.median(tempos["depois"])
    return {
        "cenario": "bytes_sinteticos_precomprimidos_em_memoria",
        "amostras_imagens": numero,
        "repeticoes": repeticoes,
        "tempo_mediano_antes_ms": round(antes * 1000, 2),
        "tempo_mediano_depois_ms": round(depois * 1000, 2),
        "variacao_tempo_percentual": round(100 * (depois / antes - 1), 2) if antes else None,
        "zip_antes_bytes": tamanhos["antes"],
        "zip_depois_bytes": tamanhos["depois"],
        "variacao_tamanho_bytes": tamanhos["depois"] - tamanhos["antes"],
        "conteudo_preservado": True,
        "dados_reais": False,
        "medicao_site_publicado": False,
        "houve_deploy": False,
    }


if __name__ == "__main__":
    print(json.dumps(comparar_zip_hf176(), ensure_ascii=False, sort_keys=True))
