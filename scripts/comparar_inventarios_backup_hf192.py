"""HF192 - compara inventarios PRIVADOS de origem e copia recuperada.

Os identificadores sao HMAC-SHA256 calculados por executor privado com chave
separada. SHA-256 de objeto deve ser calculado sobre os bytes REAIS em ambas as
pontas. Nenhuma consulta de producao, rede ou gravacao nesta ferramenta.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_MAX_BYTES = 16 * 1024 * 1024
_MAX_ITENS = 100_000


def _numero(n):
    return type(n) is int and n >= 0


def _ler_inventario(caminho, papel):
    p = Path(caminho)
    if p.is_symlink() or not p.is_file():
        raise ValueError("inventario_ausente")
    try:
        if p.stat().st_size > _MAX_BYTES:
            raise ValueError("inventario_grande_demais")
        documento = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("inventario_ilegivel") from exc
    if (not isinstance(documento, dict)
            or documento.get("versao") != 1
            or documento.get("papel") != papel
            or not isinstance(documento.get("snapshot"), str)
            or not _DIGEST.fullmatch(documento["snapshot"])
            or not isinstance(documento.get("itens"), list)):
        raise ValueError("formato_invalido")
    itens = documento["itens"]
    if len(itens) > _MAX_ITENS:
        raise ValueError("inventario_grande_demais")
    mapa = {}
    for item in itens:
        if not isinstance(item, dict):
            raise ValueError("entrada_invalida")
        tipo, ident = item.get("tipo"), item.get("id_hmac")
        if tipo not in ("tabela", "bucket", "objeto") or not isinstance(ident, str) or not _DIGEST.fullmatch(ident):
            raise ValueError("identificador_invalido")
        chave = (tipo, ident)
        if chave in mapa:
            raise ValueError("identificador_duplicado")
        if tipo == "tabela":
            if not _numero(item.get("linhas")):
                raise ValueError("tabela_invalida")
            valor = item["linhas"]
        elif tipo == "bucket":
            valor = None
        else:
            bucket, sha, tamanho = item.get("bucket_hmac"), item.get("sha256"), item.get("bytes")
            if (not isinstance(bucket, str) or not _DIGEST.fullmatch(bucket)
                    or not isinstance(sha, str) or not _DIGEST.fullmatch(sha)
                    or not _numero(tamanho)):
                raise ValueError("objeto_invalido")
            valor = (bucket, tamanho, sha)
        mapa[chave] = valor
    bucket_ids = {ident for tipo, ident in mapa if tipo == "bucket"}
    if any(val[0] not in bucket_ids for (tipo, _), val in mapa.items() if tipo == "objeto"):
        raise ValueError("objeto_sem_bucket")
    totais = Counter(tipo for tipo, _ in mapa)
    if not totais["tabela"]:
        raise ValueError("tabelas_ausentes")
    return documento["snapshot"], mapa, totais


def comparar_inventarios_hf192(origem, copia, *, tabelas, buckets, objetos):
    """Compara identificadores e conteudos por item sem revelar nomes nos logs."""
    if not all(_numero(n) for n in (tabelas, buckets, objetos)):
        raise ValueError("contagens_invalidas")
    try:
        snap_fonte, fonte, totais_fonte = _ler_inventario(origem, "origem")
        snap_copia, recuperado, totais_copia = _ler_inventario(copia, "copia")
    except ValueError as exc:
        return {"inventarios_iguais": False, "restauracao_comprovada": False,
                "erros": [str(exc)]}
    erros = []
    if snap_fonte != snap_copia:
        erros.append("snapshots_diferentes")
    esperados = {"tabela": tabelas, "bucket": buckets, "objeto": objetos}
    for tipo, n in esperados.items():
        if totais_fonte[tipo] != n or totais_copia[tipo] != n:
            erros.append("contagem_" + tipo + "_divergente")
    if fonte.keys() != recuperado.keys():
        erros.append("identificadores_diferentes")
    if any(fonte[chave] != recuperado[chave] for chave in fonte.keys() & recuperado.keys()):
        erros.append("conteudo_ou_tamanho_divergente")
    return {
        "inventarios_iguais": not erros, "restauracao_comprovada": False,
        "tabelas_conferidas": len([1 for tipo, _ in fonte if tipo == "tabela"]),
        "buckets_conferidos": totais_fonte["bucket"],
        "objetos_conferidos": totais_fonte["objeto"],
        "erros": sorted(set(erros)),
    }


def main():
    p = argparse.ArgumentParser(description="HF192: compara inventarios OFFLINE; nao testa recuperacao do servico")
    p.add_argument("origem")
    p.add_argument("copia")
    p.add_argument("--tabelas", type=int, required=True)
    p.add_argument("--buckets", type=int, required=True)
    p.add_argument("--objetos", type=int, required=True)
    args = p.parse_args()
    try:
        r = comparar_inventarios_hf192(
            args.origem, args.copia, tabelas=args.tabelas,
            buckets=args.buckets, objetos=args.objetos,
        )
    except ValueError:
        r = {"inventarios_iguais": False, "restauracao_comprovada": False,
             "erros": ["parametros_invalidos"]}
    print(json.dumps(r, sort_keys=True))
    return 0 if r["inventarios_iguais"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
