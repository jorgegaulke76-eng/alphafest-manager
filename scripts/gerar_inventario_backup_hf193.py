"""HF193: gera inventarios OFFLINE compativeis com HF192 em executor privado.

Entrada: relatorio local privado de tabelas/buckets/objetos, com caminhos locais
para bytes dos objetos. Nao descobre Supabase, nao exporta dados e NAO restaura.
Os numeros de linhas sao declarados; hashes de objetos sao lidos dos bytes reais.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import stat
from pathlib import Path

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_MAX_INPUT = 16 * 1024 * 1024
_MAX_ITEMS = 100_000
_ENV = "ALPHAFEST_BACKUP_INVENTORY_HMAC_KEY_HEX"


def _pasta_privada(p):
    """Exige diretorio regular privado pertencente ao executor (POSIX)."""
    try:
        st = p.lstat()
        return (stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid()
                and st.st_mode & 0o077 == 0)
    except OSError:
        return False


def _arquivo_privado(st):
    return (stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()
            and st.st_mode & 0o077 == 0)


def _id_hmac(chave, dominio, *partes):
    texto = "\0".join((dominio, *partes)).encode("utf-8")
    return hmac.new(chave, texto, hashlib.sha256).hexdigest()


def _hash_arquivo(caminho):
    """Ler arquivo regular via NOFOLLOW quando disponivel e sem seguir symlink."""
    p = Path(caminho)
    if p.is_symlink():
        raise ValueError("objeto_link_inseguro")
    if not _pasta_privada(p.parent):
        raise ValueError("pasta_objeto_nao_privada")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(p, flags)
        with os.fdopen(fd, "rb") as fonte:
            if not _arquivo_privado(os.fstat(fonte.fileno())):
                raise ValueError("objeto_nao_privado")
            h, tamanho = hashlib.sha256(), 0
            for bloco in iter(lambda: fonte.read(1024 * 1024), b""):
                tamanho += len(bloco)
                h.update(bloco)
            return h.hexdigest(), tamanho
    except OSError as exc:
        raise ValueError("objeto_ilegivel") from exc


def gerar_inventario_hf193(relatorio, destino, *, papel, snapshot, chave):
    """Cria arquivo privado EXCLUSIVO; recusa caminhos inseguros e duplicatas."""
    if papel not in ("origem", "copia") or not isinstance(snapshot, str) or not _DIGEST.fullmatch(snapshot):
        raise ValueError("parametros_invalidos")
    if type(chave) is not bytes or len(chave) != 32:
        raise ValueError("chave_invalida")
    entrada, saida = Path(relatorio), Path(destino)
    if not _pasta_privada(entrada.parent) or not _pasta_privada(saida.parent):
        raise ValueError("diretorio_nao_privado")
    if entrada.is_symlink():
        raise ValueError("relatorio_invalido")
    if saida.exists() or saida.is_symlink():
        raise ValueError("destino_ja_existe")
    try:
        # HF194: descritor aberto com NOFOLLOW e validado por fstat.
        # Evita confiar apenas em checagens de caminho antes da leitura.
        flags_leitura = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(entrada, flags_leitura)
        with os.fdopen(fd, "rb") as origem:
            estado = os.fstat(origem.fileno())
            if not _arquivo_privado(estado) or estado.st_size > _MAX_INPUT:
                raise ValueError("relatorio_nao_privado")
            bruto = origem.read(_MAX_INPUT + 1)
            if len(bruto) > _MAX_INPUT:
                raise ValueError("relatorio_grande_demais")
        dados = json.loads(bruto.decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("relatorio_ilegivel") from exc
    if (not isinstance(dados, dict) or dados.get("versao") != 1
            or not all(isinstance(dados.get(k), list) for k in ("tabelas", "buckets", "objetos"))):
        raise ValueError("formato_invalido")
    tabelas, buckets, objetos = (dados[k] for k in ("tabelas", "buckets", "objetos"))
    if not tabelas or len(tabelas) + len(buckets) + len(objetos) > _MAX_ITEMS:
        raise ValueError("quantidade_invalida")
    saida_itens, usados = [], set()
    buckets_conhecidos = set()
    def adicionar(tipo, nome, item):
        identidade = (tipo, nome)
        if identidade in usados:
            raise ValueError("identificador_duplicado")
        usados.add(identidade)
        saida_itens.append(item)
    for item in tabelas:
        if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                or not item["nome"].strip() or type(item.get("linhas")) is not int
                or item["linhas"] < 0):
            raise ValueError("tabela_invalida")
        nome = item["nome"]
        adicionar("tabela", nome, {"tipo": "tabela", "id_hmac": _id_hmac(chave, "tabela", nome),
                                   "linhas": item["linhas"]})
    for nome in buckets:
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError("bucket_invalido")
        buckets_conhecidos.add(nome)
        adicionar("bucket", nome, {"tipo": "bucket", "id_hmac": _id_hmac(chave, "bucket", nome)})
    for item in objetos:
        if not isinstance(item, dict):
            raise ValueError("objeto_invalido")
        bucket, nome, local = item.get("bucket"), item.get("nome"), item.get("arquivo_local")
        if (not isinstance(bucket, str) or bucket not in buckets_conhecidos
                or not isinstance(nome, str) or not nome.strip()
                or not isinstance(local, str) or not local):
            raise ValueError("objeto_invalido")
        sha, tamanho = _hash_arquivo(local)
        adicionar("objeto", bucket + "\0" + nome, {
            "tipo": "objeto", "id_hmac": _id_hmac(chave, "objeto", bucket, nome),
            "bucket_hmac": _id_hmac(chave, "bucket", bucket),
            "bytes": tamanho, "sha256": sha,
        })
    inventario = {"versao": 1, "papel": papel, "snapshot": snapshot, "itens": saida_itens}
    # Nao sobrescreve. Pasta privada, arquivo 0600, sem nomes ou caminhos legiveis.
    texto = json.dumps(inventario, ensure_ascii=False, separators=(",", ":"))
    if len(texto.encode("utf-8")) > _MAX_INPUT:
        raise ValueError("inventario_grande_demais")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(saida, flags, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
    except OSError as exc:
        raise ValueError("destino_indisponivel") from exc
    return {"inventario_gerado": True, "tabelas": len(tabelas),
            "buckets": len(buckets), "objetos": len(objetos),
            "restauracao_comprovada": False}


def main():
    p = argparse.ArgumentParser(description="HF193: transforma relatorio local privado em inventario HF192")
    p.add_argument("relatorio")
    p.add_argument("destino")
    p.add_argument("--papel", required=True, choices=("origem", "copia"))
    p.add_argument("--snapshot", required=True, help="ID aleatorio igual nos dois ambientes (64 hex)")
    args = p.parse_args()
    try:
        chave_texto = os.environ.get(_ENV, "")
        if len(chave_texto) != 64:
            raise ValueError("chave_ausente")
        chave = bytes.fromhex(chave_texto)
        resultado = gerar_inventario_hf193(args.relatorio, args.destino, papel=args.papel,
                                           snapshot=args.snapshot, chave=chave)
        passou = True
    except (ValueError, OSError):
        resultado = {"inventario_gerado": False, "restauracao_comprovada": False,
                     "erros": ["entrada_ou_ambiente_invalido"]}
        passou = False
    print(json.dumps(resultado, sort_keys=True))
    return 0 if passou else 1


if __name__ == "__main__":
    raise SystemExit(main())
