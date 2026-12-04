"""HF202: empacota SQL e Storage por streaming em diretórios Linux privados.

Compatível com HF200 e HF196. Nunca contata Supabase ou produz backup completo.
Leitura de dados em blocos, sem carregar SQL nem objetos inteiros na RAM.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import tarfile

SQL = ("roles.sql", "schema.sql", "data.sql")
MAX_INVENTARIO = 16 * 1024 * 1024
MAX_OBJETOS = 100000
BLOCO = 1024 * 1024


def _em_arvore_git(path):
    """Bloqueia checkout Git e worktree com arquivo .git, inclusive via pais."""
    real = Path(path).resolve()
    return any((pai / ".git").exists() or (pai / ".git").is_symlink()
               for pai in (real, *real.parents))


def _sobrepostos(origem, destino):
    """Origem e destino nao podem compartilhar pasta ancestral/descendente."""
    a, b = Path(origem).resolve(), Path(destino).resolve()
    return a == b or a in b.parents or b in a.parents


def _privado(path, *, pasta=False):
    try:
        s = path.lstat()
        correto = stat.S_ISDIR(s.st_mode) if pasta else stat.S_ISREG(s.st_mode)
        return correto and s.st_uid == os.getuid() and s.st_mode & 0o077 == 0
    except OSError:
        return False


@contextmanager
def _abrir_privado(path):
    if not _privado(path.parent, pasta=True):
        raise ValueError("pasta_origem_nao_privada")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError("arquivo_origem_ilegivel") from exc
    with os.fdopen(fd, "rb") as f:
        s = os.fstat(f.fileno())
        if (not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid()
                or s.st_mode & 0o077):
            raise ValueError("arquivo_origem_nao_privado")
        yield f, s.st_size


def _hash_stream(path, *, tamanho=None, sha=None):
    with _abrir_privado(path) as (f, size):
        if tamanho is not None and size != tamanho:
            raise ValueError("objeto_corrompido")
        h = hashlib.sha256()
        lidos = 0
        while True:
            chunk = f.read(BLOCO)
            if not chunk:
                break
            h.update(chunk)
            lidos += len(chunk)
        if lidos != size or (sha is not None and h.hexdigest() != sha):
            raise ValueError("objeto_corrompido")
        return size, h.hexdigest()


class _LeitorHash:
    """Lê bytes sob demanda e verifica hash durante escrita no tar."""
    def __init__(self, f):
        self.f = f
        self.h = hashlib.sha256()
        self.lidos = 0

    def read(self, n=-1):
        bloco = self.f.read(min(BLOCO, n) if n >= 0 else BLOCO)
        self.h.update(bloco)
        self.lidos += len(bloco)
        return bloco


def _tar_info(nome, tamanho):
    m = tarfile.TarInfo(nome)
    m.size = tamanho
    m.mode = 0o600
    m.mtime = 0
    m.uid = m.gid = 0
    return m


def _adicionar_arquivo(tar, nome, path, tamanho, sha):
    with _abrir_privado(path) as (f, real):
        if real != tamanho:
            raise ValueError("objeto_corrompido")
        reader = _LeitorHash(f)
        tar.addfile(_tar_info(nome, tamanho), reader)
        # Um arquivo que muda de tamanho ou de conteúdo no meio da cópia falha.
        if reader.lidos != tamanho or reader.h.hexdigest() != sha:
            raise ValueError("objeto_corrompido")


def preparar_pacotes_hf200(pasta_sql, inventario_storage, destino, *,
                            app_rows, executar=False):
    """Compatível com HF200; mantém backup_completo e restauracao false."""
    db, indice, saida = Path(pasta_sql), Path(inventario_storage), Path(destino)
    if type(app_rows) is not int or app_rows < 0:
        raise ValueError("linhas_invalidas")
    if not _privado(db, pasta=True) or not _privado(saida, pasta=True):
        raise ValueError("diretorio_nao_privado")
    # HF255: tar de banco/Storage permanece em claro ate a cifragem HF196.
    # Nunca ler ou escrever intermediarios em arvore Git, inclusive worktree.
    if any(_em_arvore_git(p) for p in (db, indice.parent, saida)):
        raise ValueError("intermediarios_em_repositorio_git")
    # Evita criar tars dentro das origens (ou escrever sobre a pasta que as
    # contem), mesmo quando o local nao e controlado por Git.
    if _sobrepostos(db, saida) or _sobrepostos(indice.parent, saida):
        raise ValueError("origem_destino_sobrepostos")
    if any(saida.iterdir()):
        raise ValueError("destino_ocupado")

    sql = {}
    for nome in SQL:
        path = db / nome
        tamanho, sha = _hash_stream(path)
        if not tamanho:
            raise ValueError("sql_vazio")
        sql[nome] = (path, tamanho, sha)

    with _abrir_privado(indice) as (f, tamanho_indice):
        if tamanho_indice > MAX_INVENTARIO:
            raise ValueError("inventario_grande")
        try:
            documento = json.loads(f.read(MAX_INVENTARIO + 1))
        except (UnicodeError, ValueError) as exc:
            raise ValueError("inventario_invalido") from exc

    if (not isinstance(documento, dict) or documento.get("versao") != 1
            or not isinstance(documento.get("buckets"), list)
            or not isinstance(documento.get("objetos"), list)):
        raise ValueError("inventario_invalido")
    buckets, objetos = documento["buckets"], documento["objetos"]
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
        if (not isinstance(bucket, str) or bucket not in normalizados
                or not isinstance(nome, str) or not nome
                or not isinstance(caminho, str) or not caminho
                or not isinstance(sha, str) or len(sha) != 64
                or any(c not in "0123456789abcdef" for c in sha)
                or type(tamanho) is not int or tamanho < 0):
            raise ValueError("metadados_objeto_invalidos")
        identidade = (bucket, nome)
        if identidade in vistos:
            raise ValueError("objeto_duplicado")
        vistos.add(identidade)
        path = Path(caminho)
        if _em_arvore_git(path.parent):
            raise ValueError("intermediarios_em_repositorio_git")
        if _sobrepostos(path.parent, saida):
            raise ValueError("origem_destino_sobrepostos")
        _hash_stream(path, tamanho=tamanho, sha=sha)
        normalizados[bucket].append((nome, path, tamanho, sha))

    if not executar:
        return {"entradas_conferidas": True, "pacotes_criados": False,
                "buckets": len(buckets), "objetos": len(objetos),
                "backup_completo": False, "restauracao_comprovada": False}

    criados = []
    try:
        def abrir_tar(nome):
            arquivo = saida / nome
            fd = os.open(arquivo, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | getattr(os, "O_NOFOLLOW", 0), 0o600)
            criados.append(arquivo)
            return os.fdopen(fd, "wb")

        with abrir_tar("postgres.tar") as out:
            with tarfile.open(fileobj=out, mode="w|") as tar:
                for nome, (path, tamanho, sha) in sql.items():
                    _adicionar_arquivo(tar, nome, path, tamanho, sha)
        spec = [{"tipo": "postgres", "id": "postgres",
                 "arquivo_local": str(saida / "postgres.tar"),
                 "app_data_rows": app_rows}]

        for i, bucket in enumerate(buckets):
            tar_nome = "bucket-" + str(i + 1) + ".tar"
            registros = []
            with abrir_tar(tar_nome) as out:
                with tarfile.open(fileobj=out, mode="w|") as tar:
                    for n, (nome, path, tamanho, sha) in enumerate(normalizados[bucket]):
                        interno = "objetos/" + str(n) + ".bin"
                        _adicionar_arquivo(tar, interno, path, tamanho, sha)
                        registros.append({"nome": nome, "arquivo": interno,
                                          "bytes": tamanho, "sha256": sha})
                    meta = json.dumps({"bucket": bucket, "objetos": registros},
                                      ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                    if len(meta) > MAX_INVENTARIO:
                        raise ValueError("inventario_grande")
                    import io
                    tar.addfile(_tar_info("indice_privado.json", len(meta)), io.BytesIO(meta))
            spec.append({"tipo": "storage", "id": "storage-" + str(i + 1),
                         "arquivo_local": str(saida / tar_nome),
                         "bucket": bucket, "objetos": len(registros)})

        path_spec = saida / "especificacao_hf196.json"
        corpo = json.dumps({"versao": 1, "arquivos": spec},
                           ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(corpo) > MAX_INVENTARIO:
            raise ValueError("inventario_grande")
        fd = os.open(path_spec, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                     | getattr(os, "O_NOFOLLOW", 0), 0o600)
        criados.append(path_spec)
        with os.fdopen(fd, "wb") as f:
            f.write(corpo)
    except Exception:
        for p in criados:
            p.unlink(missing_ok=True)
        raise
    return {"entradas_conferidas": True, "pacotes_criados": True,
            "pacotes": len(spec), "buckets": len(buckets), "objetos": len(objetos),
            "backup_completo": False, "restauracao_comprovada": False}


def main():
    p = argparse.ArgumentParser(description="HF202: tar privado em streaming para HF196")
    p.add_argument("pasta_sql")
    p.add_argument("inventario_storage")
    p.add_argument("destino")
    p.add_argument("--app-rows", type=int, required=True)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    try:
        resultado = preparar_pacotes_hf200(args.pasta_sql, args.inventario_storage,
                                           args.destino, app_rows=args.app_rows,
                                           executar=args.execute)
        ok = True
    except (ValueError, OSError, UnicodeError):
        resultado = {"entradas_conferidas": False, "pacotes_criados": False,
                     "backup_completo": False, "restauracao_comprovada": False,
                     "erros": ["entradas_invalidas"]}
        ok = False
    print(json.dumps(resultado, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
