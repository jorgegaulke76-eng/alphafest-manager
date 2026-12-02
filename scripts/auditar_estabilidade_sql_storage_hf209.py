"""HF209: compara quatro leituras declaradas de SQL e Storage, sem rede.

Nao prova snapshot transacional. Somente evidencias privadas, com contagens
e SHA-256 declarados. A origem deve ser auditada por outro mecanismo.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat

REF = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
HEX = re.compile(r"^[0-9a-f]{64}$")
MAX_BYTES = 4 * 1024 * 1024
MAX_ITEMS = 100000


def _privado(path):
    p = Path(path)
    try:
        d, f = p.parent.lstat(), p.lstat()
        if (not stat.S_ISDIR(d.st_mode) or d.st_uid != os.getuid()
                or d.st_mode & 0o077 or not stat.S_ISREG(f.st_mode)
                or f.st_uid != os.getuid() or f.st_mode & 0o077
                or f.st_size > MAX_BYTES):
            raise ValueError("arquivo_nao_privado")
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as h:
            st = os.fstat(h.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
                raise ValueError("arquivo_nao_privado")
            data = h.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("arquivo_grande")
        return json.loads(data)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("arquivo_invalido") from exc


def _instante(valor):
    if not isinstance(valor, str) or not re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", valor):
        raise ValueError("horario_invalido")
    try:
        return datetime.strptime(valor, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError("horario_invalido") from exc


def _normalizar(doc, *, dominio, projeto, snapshot):
    if not isinstance(doc, dict) or set(doc) != {
            "versao", "dominio", "projeto", "snapshot", "coletado_em", "objetos"}:
        raise ValueError("estrutura_invalida")
    if type(doc["versao"]) is not int or doc["versao"] != 1:
        raise ValueError("versao_invalida")
    if doc["dominio"] != dominio or doc["projeto"] != projeto or doc["snapshot"] != snapshot:
        raise ValueError("identidade_divergente")
    t = _instante(doc["coletado_em"])
    rows = doc["objetos"]
    if not isinstance(rows, list) or len(rows) > MAX_ITEMS:
        raise ValueError("objetos_invalidos")
    found = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "bytes", "sha256"}:
            raise ValueError("objeto_invalido")
        ident, count, digest = row["id"], row["bytes"], row["sha256"]
        if not isinstance(ident, str) or not re.fullmatch(r"a[0-9a-f]{32}", ident):
            raise ValueError("id_invalido")
        if type(count) is not int or not 0 <= count <= 2**63 - 1:
            raise ValueError("bytes_invalidos")
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError("hash_invalido")
        if ident in found:
            raise ValueError("id_duplicado")
        found[ident] = (count, digest)
    return t, found


def auditar_estabilidade_hf209(sql_antes, storage_antes, sql_depois,
                              storage_depois, *, projeto, snapshot):
    """Compara apenas declaracoes locais; nao garante momento de backup."""
    if not isinstance(projeto, str) or not REF.fullmatch(projeto):
        raise ValueError("projeto_invalido")
    if not isinstance(snapshot, str) or not HEX.fullmatch(snapshot):
        raise ValueError("snapshot_invalido")
    entradas = (
        ("sql", sql_antes),
        ("storage", storage_antes),
        ("sql", sql_depois),
        ("storage", storage_depois),
    )
    leituras = [_normalizar(_privado(p), dominio=d, projeto=projeto, snapshot=snapshot)
                for d, p in entradas]
    tempos = [t for t, _ in leituras]
    if tempos != sorted(tempos) or len(set(tempos)) != 4:
        raise ValueError("horarios_desordenados_ou_iguais")
    if (tempos[-1] - tempos[0]).total_seconds() > 24 * 3600:
        raise ValueError("janela_maior_24h")
    def comparar(x, y):
        a, b = leituras[x][1], leituras[y][1]
        return {
            "antes": len(a), "depois": len(b),
            "ausentes": len(a.keys() - b.keys()),
            "novos": len(b.keys() - a.keys()),
            "alterados": sum(a[k] != b[k] for k in a.keys() & b.keys()),
        }
    sql = comparar(0, 2)
    storage = comparar(1, 3)
    estavel = not any(sql[k] for k in ("ausentes", "novos", "alterados")) and not any(
        storage[k] for k in ("ausentes", "novos", "alterados"))
    return {
        "comparacao_executada": True,
        "sql": sql, "storage": storage,
        "inventarios_declarados_estaveis": estavel,
        "origem_verificada_independentemente": False,
        "escrita_suspensa_comprovada": False,
        "snapshot_transacional_comprovado": False,
        "backup_completo": False,
        "restauracao_comprovada": False,
    }


def main():
    parser = argparse.ArgumentParser(description="HF209: comparar inventarios privados")
    for nome in ("sql_antes", "storage_antes", "sql_depois", "storage_depois"):
        parser.add_argument(nome)
    parser.add_argument("--projeto", required=True)
    parser.add_argument("--snapshot", required=True)
    args = parser.parse_args()
    try:
        result = auditar_estabilidade_hf209(
            args.sql_antes, args.storage_antes, args.sql_depois, args.storage_depois,
            projeto=args.projeto, snapshot=args.snapshot)
        ok = True
    except (ValueError, OSError, TypeError):
        result = {"comparacao_executada": False, "backup_completo": False,
                  "restauracao_comprovada": False, "erros": ["inventarios_invalidos"]}
        ok = False
    print(json.dumps(result, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
