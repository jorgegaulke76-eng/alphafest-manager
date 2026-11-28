"""HF88 — prova de recuperacao offline, sem conexão ao banco de producao.

Decifra um arquivo HF86 em memoria, valida o snapshot e importa em SQLite
temporario. Nao existe funcao de escrita em Supabase ou Postgres neste modulo.
Somente metadados e contagens saem nos relatórios.
"""
from __future__ import annotations

from datetime import datetime, timezone
import gzip
import json
import sqlite3
from typing import Any
import zlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from scripts.hf86_backup_externo import (
    AAD, MAGIC, MAX_SNAPSHOT_BYTES, PROJECT_HOST, SCHEMA,
    BackupError, validar_documentos,
)


def recuperar_para_sqlite_isolado(envelope: bytes, chave: bytes) -> dict[str, Any]:
    """Exercita restauracao real local, sem expor conteudo dos documentos."""
    if len(chave) != 32 or not isinstance(envelope, bytes) or not envelope.startswith(MAGIC):
        raise BackupError("Formato ou chave invalidos.")
    if len(envelope) < len(MAGIC) + 28:
        raise BackupError("Copia cifrada incompleta.")
    inicio = len(MAGIC)
    try:
        comprimido = AESGCM(chave).decrypt(
            envelope[inicio:inicio + 12], envelope[inicio + 12:], AAD
        )
        inflator = zlib.decompressobj(16 + zlib.MAX_WBITS)
        bruto = inflator.decompress(comprimido, MAX_SNAPSHOT_BYTES + 1)
        if len(bruto) > MAX_SNAPSHOT_BYTES or not inflator.eof or inflator.unused_data:
            raise BackupError("Conteudo invalido ou acima do limite.")
        snapshot = json.loads(bruto)
    except BackupError:
        raise
    except (ValueError, TypeError, zlib.error, UnicodeError):
        raise BackupError("Conteudo do arquivo nao pode ser restaurado.") from None
    except Exception as exc:
        # Sem valores de secrets ou documentos em logs.
        raise BackupError("Falha de autenticacao ou decifragem.") from None
    if not isinstance(snapshot, dict) or snapshot.get("schema") != SCHEMA \
        or snapshot.get("source") != PROJECT_HOST \
        or snapshot.get("table") != "public.app_data":
        raise BackupError("Backup pertence a esquema ou projeto inesperado.")
    docs = snapshot.get("documents")
    if not isinstance(docs, list) or snapshot.get("count") != len(docs):
        raise BackupError("Contagem de documentos do arquivo inconsistente.")
    docs = validar_documentos(docs)
    # Banco totalmente isolado, em memoria, sem URI para rede e sem persistencia.
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("create table docs (key text primary key, value text not null, updated_at text)")
        for d in docs:
            conn.execute("insert into docs values (?,?,?)", (
                d["key"], json.dumps(d["value"], sort_keys=True, ensure_ascii=False), d["updated_at"]
            ))
        total = conn.execute("select count(*) from docs").fetchone()[0]
        if total != len(docs):
            raise BackupError("Teste isolado nao recuperou todos os documentos.")
        for d in docs:
            restored = conn.execute("select value from docs where key=?", (d["key"],)).fetchone()
            if restored is None or json.loads(restored[0]) != d["value"]:
                raise BackupError("Validacao de documento restaurado falhou.")
    finally:
        conn.close()
    return {
        "teste": "recuperacao_em_sqlite_temporario",
        "sucesso": True,
        "documentos_recuperados": total,
        "esquema": SCHEMA,
        "origem": PROJECT_HOST,
        "producao_alterada": False,
        "restauracao_postgresql_testada": False,
        "contém_dados_pessoais_no_relatorio": False,
    }
