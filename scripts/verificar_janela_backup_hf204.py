"""HF204: verifica evidencias DECLARADAS e arquivos locais de janela de backup.

Offline, leitura apenas, nao suspende escrita e nao prova snapshot.
Nao usar resultado isolado como autorizacao de backup ou restauracao.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat

_ETAPAS = ("escrita_suspensa", "suspensao_verificada", "sql_inicio", "sql_fim",
           "storage_inicio", "storage_fim", "auditoria_final",
           "escrita_retomada")
_SQL = ("roles.sql", "schema.sql", "data.sql")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_REF = re.compile(r"^[a-z0-9]{20}$")
_MAX_INDICE = 16 * 1024 * 1024
_MAX_EVIDENCIA = 64 * 1024
_MAX_INTERVALO = 24 * 60 * 60


def _pasta_privada(p):
    try:
        st = p.lstat()
        return (stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid()
                and not (st.st_mode & 0o077))
    except OSError:
        return False


@contextmanager
def _ler_privado(p):
    if not _pasta_privada(p.parent):
        raise ValueError("diretorio_nao_privado")
    try:
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError("arquivo_ilegivel") from exc
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid()
                or st.st_mode & 0o077):
            raise ValueError("arquivo_nao_privado")
        yield f, st.st_size


def _ler_json(p, limite):
    with _ler_privado(p) as (f, size):
        if size > limite:
            raise ValueError("json_grande")
        try:
            return json.loads(f.read(limite + 1))
        except (ValueError, UnicodeError) as exc:
            raise ValueError("json_invalido") from exc


def _hash(p):
    with _ler_privado(p) as (f, size):
        h = hashlib.sha256()
        total = 0
        for parte in iter(lambda: f.read(1024 * 1024), b""):
            h.update(parte)
            total += len(parte)
        if total != size:
            raise ValueError("arquivo_alterado")
        return h.hexdigest()


def _hora(valor):
    if not isinstance(valor, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", valor):
        raise ValueError("hora_invalida")
    try:
        return datetime.strptime(valor, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError("hora_invalida") from exc


def verificar_janela_hf204(evidencia, sql_dir, indice_storage, *,
                           projeto_esperado, snapshot_esperado):
    """Valida ordem temporal declarada, identidade e hashes locais.

    O registro de suspensao e declaracao do operador, nao bloqueio tecnico.
    """
    if not isinstance(projeto_esperado, str) or not _REF.fullmatch(projeto_esperado):
        raise ValueError("projeto_invalido")
    if not isinstance(snapshot_esperado, str) or not _SHA.fullmatch(snapshot_esperado):
        raise ValueError("snapshot_invalido")
    evid = _ler_json(Path(evidencia), _MAX_EVIDENCIA)
    if not isinstance(evid, dict) or evid.get("versao") != 1:
        raise ValueError("evidencia_invalida")
    if (evid.get("projeto") != projeto_esperado or
            evid.get("snapshot") != snapshot_esperado):
        raise ValueError("identidade_divergente")
    eventos = evid.get("eventos")
    if not isinstance(eventos, dict) or set(eventos) != set(_ETAPAS):
        raise ValueError("eventos_incompletos")
    horas = [_hora(eventos[chave]) for chave in _ETAPAS]
    if any(a >= b for a, b in zip(horas, horas[1:])):
        raise ValueError("ordem_eventos_invalida")
    if (horas[-1] - horas[0]).total_seconds() > _MAX_INTERVALO:
        raise ValueError("janela_grande_demais")
    pasta_sql = Path(sql_dir)
    if not _pasta_privada(pasta_sql):
        raise ValueError("pasta_sql_nao_privada")
    sha_sql = evid.get("sql_sha256")
    if not isinstance(sha_sql, dict) or set(sha_sql) != set(_SQL):
        raise ValueError("sql_incompleto")
    for nome in _SQL:
        esperado = sha_sql[nome]
        if not isinstance(esperado, str) or not _SHA.fullmatch(esperado):
            raise ValueError("hash_sql_invalido")
        if _hash(pasta_sql / nome) != esperado:
            raise ValueError("sql_divergente")
    storage = evid.get("storage")
    if not isinstance(storage, dict) or not isinstance(storage.get("inventario_sha256"), str):
        raise ValueError("storage_invalido")
    if not _SHA.fullmatch(storage["inventario_sha256"]):
        raise ValueError("hash_storage_invalido")
    path_indice = Path(indice_storage)
    if _hash(path_indice) != storage["inventario_sha256"]:
        raise ValueError("inventario_divergente")
    indice = _ler_json(path_indice, _MAX_INDICE)
    if (not isinstance(indice, dict) or indice.get("versao") != 1
            or not isinstance(indice.get("buckets"), list)
            or not isinstance(indice.get("objetos"), list)):
        raise ValueError("inventario_invalido")
    buckets, objetos = indice["buckets"], indice["objetos"]
    if (not buckets or len(buckets) != len(set(buckets))
            or any(not isinstance(b, str) or not b for b in buckets)
            or len(objetos) > 100000):
        raise ValueError("buckets_invalidos")
    if (type(storage.get("buckets")) is not int or
            type(storage.get("objetos")) is not int or
            storage["buckets"] != len(buckets) or
            storage["objetos"] != len(objetos)):
        raise ValueError("contagens_divergentes")
    ids = set()
    for item in objetos:
        if (not isinstance(item, dict) or item.get("bucket") not in buckets
                or not isinstance(item.get("nome"), str) or not item["nome"]):
            raise ValueError("objeto_invalido")
        identidade = (item["bucket"], item["nome"])
        if identidade in ids:
            raise ValueError("objeto_duplicado")
        ids.add(identidade)
    return {
        "evidencias_locais_conferidas": True,
        "ordem_declarada_valida": True,
        "arquivos_sql_conferidos": len(_SQL),
        "buckets_declarados": len(buckets),
        "objetos_declarados": len(objetos),
        "suspensao_de_escrita_comprovada": False,
        "snapshot_transacional_comprovado": False,
        "backup_completo": False,
        "restauracao_comprovada": False,
    }


def main():
    p = argparse.ArgumentParser(description="HF204: conferir janela DECLARADA sem rede")
    p.add_argument("evidencia")
    p.add_argument("pasta_sql")
    p.add_argument("inventario_storage")
    p.add_argument("--projeto", required=True)
    p.add_argument("--snapshot", required=True)
    args = p.parse_args()
    try:
        result = verificar_janela_hf204(
            args.evidencia, args.pasta_sql, args.inventario_storage,
            projeto_esperado=args.projeto, snapshot_esperado=args.snapshot)
        sucesso = True
    except (OSError, ValueError):
        result = {"evidencias_locais_conferidas": False, "backup_completo": False,
                  "restauracao_comprovada": False, "erros": ["janela_invalida"]}
        sucesso = False
    print(json.dumps(result, sort_keys=True))
    return 0 if sucesso else 1


if __name__ == "__main__":
    raise SystemExit(main())
