"""HF200: organiza SQL da HF198 + bytes Storage da HF199 em tar privados.

Funciona offline. Dry-run por padrao. Gera especificacao para HF196,
SEM alegar integridade da origem, consistencia temporal ou recuperacao.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tarfile

SQL = ("roles.sql", "schema.sql", "data.sql")
MAX_INVENTARIO = 16 * 1024 * 1024
MAX_OBJETOS = 100000


def _privado(path, *, pasta=False):
    try:
        s = path.lstat()
        tipo_ok = stat.S_ISDIR(s.st_mode) if pasta else stat.S_ISREG(s.st_mode)
        return tipo_ok and s.st_uid == os.getuid() and s.st_mode & 0o077 == 0
    except OSError:
        return False


def _leitura(path):
    """Abrir arquivo regular privado, sem seguir symlinks finais."""
    if not _privado(path.parent, pasta=True):
        raise ValueError("pasta_origem_nao_privada")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            s = os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077:
                raise ValueError("arquivo_origem_nao_privado")
            return f.read()
    except OSError as exc:
        raise ValueError("arquivo_origem_ilegivel") from exc


def _tar_member(tar, name, data):
    item = tarfile.TarInfo(name)
    item.size = len(data)
    item.mtime = 0
    item.mode = 0o600
    item.uid = item.gid = 0
    tar.addfile(item, io.BytesIO(data))


def preparar_pacotes_hf200(pasta_sql, inventario_storage, destino, *,
                            app_rows, executar=False):
    """Retorna apenas contagens; nunca imprime nomes ou dados de clientes."""
    db, indice, saida = Path(pasta_sql), Path(inventario_storage), Path(destino)
    if type(app_rows) is not int or app_rows < 0:
        raise ValueError("linhas_invalidas")
    if not _privado(db, pasta=True) or not _privado(saida, pasta=True):
        raise ValueError("diretorio_nao_privado")
    if any(saida.iterdir()):
        raise ValueError("destino_ocupado")
    sql = {}
    for nome in SQL:
        bruto = _leitura(db / nome)
        if not bruto:
            raise ValueError("sql_vazio")
        sql[nome] = bruto
    bruto_indice = _leitura(indice)
    if len(bruto_indice) > MAX_INVENTARIO:
        raise ValueError("inventario_grande")
    try:
        documento = json.loads(bruto_indice)
    except (UnicodeError, ValueError) as exc:
        raise ValueError("inventario_invalido") from exc
    if (not isinstance(documento, dict) or documento.get("versao") != 1
            or not isinstance(documento.get("buckets"), list)
            or not isinstance(documento.get("objetos"), list)):
        raise ValueError("inventario_invalido")
    buckets = documento["buckets"]
    objetos = documento["objetos"]
    if (not buckets or any(not isinstance(b, str) or not b.strip() for b in buckets)
            or len(set(buckets)) != len(buckets) or len(objetos) > MAX_OBJETOS):
        raise ValueError("buckets_ou_objetos_invalidos")
    normalizados = {b: [] for b in buckets}
    vistos = set()
    for obj in objetos:
        if not isinstance(obj, dict):
            raise ValueError("objeto_invalido")
        bucket, nome, caminho = obj.get("bucket"), obj.get("nome"), obj.get("arquivo_local")
        sha, tamanho = obj.get("sha256"), obj.get("bytes")
        if (bucket not in normalizados or not isinstance(nome, str) or not nome
                or not isinstance(caminho, str) or not caminho
                or not isinstance(sha, str) or len(sha) != 64
                or any(c not in "0123456789abcdef" for c in sha)
                or type(tamanho) is not int or tamanho < 0):
            raise ValueError("metadados_objeto_invalidos")
        identidade = (bucket, nome)
        if identidade in vistos:
            raise ValueError("objeto_duplicado")
        vistos.add(identidade)
        data = _leitura(Path(caminho))
        if len(data) != tamanho or hashlib.sha256(data).hexdigest() != sha:
            raise ValueError("objeto_corrompido")
        normalizados[bucket].append((nome, data, sha))
    # Os arquivos SQL e objetos sao lidos integralmente no dry-run.
    # Nao garante imutabilidade da origem nem consistencia de snapshot.
    if not executar:
        return {"entradas_conferidas": True, "pacotes_criados": False,
                "buckets": len(buckets), "objetos": len(objetos),
                "backup_completo": False, "restauracao_comprovada": False}
    criados = []
    try:
        def abrir_tar(nome):
            destino_tar = saida / nome
            fd = os.open(destino_tar, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            criados.append(destino_tar)
            return os.fdopen(fd, "wb")
        with abrir_tar("postgres.tar") as out:
            with tarfile.open(fileobj=out, mode="w|") as tar:
                for nome, data in sql.items():
                    _tar_member(tar, nome, data)
        especificacao = [{"tipo": "postgres", "id": "postgres",
                          "arquivo_local": str(saida / "postgres.tar"),
                          "app_data_rows": app_rows}]
        for i, bucket in enumerate(buckets):
            nome_tar = "bucket-" + str(i + 1) + ".tar"
            registros = []
            with abrir_tar(nome_tar) as out:
                with tarfile.open(fileobj=out, mode="w|") as tar:
                    for numero, (nome, data, sha) in enumerate(normalizados[bucket]):
                        interno = "objetos/" + str(numero) + ".bin"
                        _tar_member(tar, interno, data)
                        registros.append({"nome": nome, "arquivo": interno,
                                          "bytes": len(data), "sha256": sha})
                    metadata = json.dumps({"bucket": bucket, "objetos": registros},
                                          ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                    _tar_member(tar, "indice_privado.json", metadata)
            especificacao.append({"tipo": "storage", "id": "storage-" + str(i + 1),
                                  "arquivo_local": str(saida / nome_tar),
                                  "bucket": bucket, "objetos": len(registros)})
        path_spec = saida / "especificacao_hf196.json"
        corpo = json.dumps({"versao": 1, "arquivos": especificacao},
                           ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        fd = os.open(path_spec, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        criados.append(path_spec)
        with os.fdopen(fd, "wb") as f:
            f.write(corpo)
    except Exception:
        for p in criados:
            p.unlink(missing_ok=True)
        raise
    return {"entradas_conferidas": True, "pacotes_criados": True,
            "pacotes": len(especificacao), "buckets": len(buckets), "objetos": len(objetos),
            "backup_completo": False, "restauracao_comprovada": False}


def main():
    p = argparse.ArgumentParser(description="HF200: preparar tar PRIVADOS para cifragem HF196")
    p.add_argument("pasta_sql")
    p.add_argument("inventario_storage")
    p.add_argument("destino")
    p.add_argument("--app-rows", type=int, required=True)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    try:
        r = preparar_pacotes_hf200(args.pasta_sql, args.inventario_storage,
                                    args.destino, app_rows=args.app_rows,
                                    executar=args.execute)
        ok = True
    except (ValueError, OSError, UnicodeError):
        r = {"entradas_conferidas": False, "pacotes_criados": False,
             "backup_completo": False, "restauracao_comprovada": False,
             "erros": ["entradas_invalidas"]}
        ok = False
    print(json.dumps(r, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
