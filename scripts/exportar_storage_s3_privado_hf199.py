"""HF203: exporta objetos Supabase S3 com dupla listagem e ETag condicional.

Leitura privada opt-in; duas passagens ajudam a detectar objetos alterados,
removidos ou adicionados. NAO equivale a snapshot consistente do banco.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess

_REF = re.compile(r"^[a-z0-9]{20}$")
_BUCKET = re.compile(r"^[a-zA-Z0-9._-]{1,120}$")
_MAX_OBJECTS = 100000
_RESERVA_MIN_BYTES = 64 * 1024 * 1024


def _destino_dentro_git(path):
    """Rejeita diretorios em qualquer arvore Git, inclusive worktrees.

    Resolve pais simbolicos antes de procurar a entrada .git. Nao le nem
    altera o repositorio; uma entrada .git pode ser pasta ou arquivo.
    """
    atual = path.resolve()
    return any((pai / ".git").exists() or (pai / ".git").is_symlink()
               for pai in (atual, *atual.parents))


def _conferir_espaco_storage(path, inventario):
    """Reserva conservadora ANTES de baixar bytes; nao garante espaco futuro."""
    previstos = sum(tam for objetos in inventario.values()
                    for tam, _etag, _data in objetos.values())
    margem = max(_RESERVA_MIN_BYTES, previstos // 10)
    if shutil.disk_usage(path).free < previstos + margem:
        raise ValueError("espaco_insuficiente_storage")



def _privado(p):
    try:
        s = p.lstat()
        return stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid() and s.st_mode & 0o077 == 0
    except OSError:
        return False


def _cli(comando, *, executor):
    resultado = executor(comando, check=False, capture_output=True, text=True)
    if resultado.returncode != 0:
        raise ValueError("erro_storage_s3")
    try:
        return json.loads(resultado.stdout)
    except (ValueError, TypeError):
        raise ValueError("resposta_s3_invalida") from None


def _verificar_buckets(base, buckets, executor):
    resposta = _cli([*base, "list-buckets", "--no-cli-pager"], executor=executor)
    lista = resposta.get("Buckets") if isinstance(resposta, dict) else None
    if (not isinstance(lista, list) or
            any(not isinstance(b, dict) or not isinstance(b.get("Name"), str) for b in lista)):
        raise ValueError("buckets_nao_listados")
    ids = {b["Name"] for b in lista}
    if len(ids) != len(lista) or ids != set(buckets):
        raise ValueError("cobertura_buckets_divergente")


def _listar_bucket(base, bucket, executor):
    """Lê todas as páginas e retorna metadados comparáveis por chave."""
    mapa, token, tokens = {}, None, set()
    while True:
        cmd = [*base, "list-objects-v2", "--bucket", bucket,
               "--max-keys", "1000", "--no-paginate", "--no-cli-pager"]
        if token:
            cmd.extend(["--continuation-token", token])
        pagina = _cli(cmd, executor=executor)
        if not isinstance(pagina, dict) or not isinstance(pagina.get("IsTruncated"), bool):
            raise ValueError("paginacao_invalida")
        itens = pagina.get("Contents", [])
        if not isinstance(itens, list):
            raise ValueError("listagem_invalida")
        for item in itens:
            if not isinstance(item, dict):
                raise ValueError("objeto_invalido")
            key, tamanho, etag, alteracao = (item.get(k) for k in
                                             ("Key", "Size", "ETag", "LastModified"))
            if (not isinstance(key, str) or not key or type(tamanho) is not int
                    or tamanho < 0 or not isinstance(etag, str) or not etag
                    or not isinstance(alteracao, str) or not alteracao):
                raise ValueError("metadados_versao_ausentes")
            if key in mapa:
                raise ValueError("objeto_duplicado")
            mapa[key] = (tamanho, etag, alteracao)
            if len(mapa) > _MAX_OBJECTS:
                raise ValueError("objetos_demais")
        if not pagina["IsTruncated"]:
            return mapa
        seguinte = pagina.get("NextContinuationToken")
        if not isinstance(seguinte, str) or not seguinte or seguinte in tokens:
            raise ValueError("token_paginacao_invalido")
        tokens.add(seguinte)
        token = seguinte


def exportar_storage_hf199(projeto, buckets_esperados, destino, *, executar=False,
                          executor=None, env=None):
    """Conferir duas leituras separadas; não assegura snapshot transacional."""
    env = os.environ if env is None else env
    if not isinstance(projeto, str) or not _REF.fullmatch(projeto):
        raise ValueError("referencia_invalida")
    if (not isinstance(buckets_esperados, list) or not buckets_esperados
            or len(buckets_esperados) != len(set(buckets_esperados))
            or any(not isinstance(v, str) or not _BUCKET.fullmatch(v)
                   for v in buckets_esperados)):
        raise ValueError("buckets_invalidos")
    pasta = Path(destino)
    if not _privado(pasta):
        raise ValueError("destino_nao_privado_ou_ocupado")
    # HF254: nao escrever arquivos de clientes em repositorios, mesmo privados.
    if _destino_dentro_git(pasta):
        raise ValueError("destino_em_repositorio_git")
    if any(pasta.iterdir()):
        raise ValueError("destino_nao_privado_ou_ocupado")
    if not executar:
        return {"destino_validado": True, "download_executado": False,
                "objetos_copiados": 0, "backup_completo": False,
                "restauracao_comprovada": False}
    if executor is None:
        if not shutil.which("aws"):
            raise ValueError("aws_cli_ausente")
        if not env.get("AWS_ACCESS_KEY_ID") or not env.get("AWS_SECRET_ACCESS_KEY"):
            raise ValueError("credenciais_privadas_ausentes")
        executor = subprocess.run
    endpoint = "https://" + projeto + ".storage.supabase.co/storage/v1/s3"
    base = ["aws", "--endpoint-url", endpoint, "s3api"]
    criados, entradas = [], []
    try:
        _verificar_buckets(base, buckets_esperados, executor)
        primeira = {}
        for bucket in buckets_esperados:
            primeira[bucket] = _listar_bucket(base, bucket, executor)
        if sum(len(x) for x in primeira.values()) > _MAX_OBJECTS:
            raise ValueError("objetos_demais")
        # Inventario completo conhecido: bloquear transferencia se o disco nao
        # comporta os bytes previstos + reserva para metadados e variacoes.
        _conferir_espaco_storage(pasta, primeira)
        for bucket in buckets_esperados:
            for chave, (tamanho_esperado, etag, alteracao) in primeira[bucket].items():
                nome = hashlib.sha256(
                    (bucket + "\0" + chave).encode("utf-8")).hexdigest() + ".bin"
                arquivo = pasta / nome
                fd = os.open(arquivo, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                             | getattr(os, "O_NOFOLLOW", 0), 0o600)
                os.close(fd)
                criados.append(arquivo)
                # Condicional S3 impede obter uma versão diferente da listada
                # quando o ETag divergir; não fornece versionamento/snapshot.
                resposta = _cli([*base, "get-object", "--bucket", bucket, "--key",
                                chave, "--if-match", etag, str(arquivo),
                                "--no-cli-pager"], executor=executor)
                tamanho = arquivo.stat().st_size
                if (tamanho != tamanho_esperado or
                        type(resposta.get("ContentLength")) is not int or
                        resposta["ContentLength"] != tamanho):
                    raise ValueError("tamanho_divergente")
                if resposta.get("ETag") != etag:
                    raise ValueError("etag_download_divergente")
                sha = hashlib.sha256()
                with arquivo.open("rb") as f:
                    for bloco in iter(lambda: f.read(1024 * 1024), b""):
                        sha.update(bloco)
                entradas.append({"bucket": bucket, "nome": chave,
                                 "arquivo_local": str(arquivo), "bytes": tamanho,
                                 "sha256": sha.hexdigest()})
        _verificar_buckets(base, buckets_esperados, executor)
        for bucket in buckets_esperados:
            segunda = _listar_bucket(base, bucket, executor)
            if segunda != primeira[bucket]:
                raise ValueError("inventario_storage_mudou")
        inventario = pasta / "inventario_storage.json"
        fd = os.open(inventario, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                     | getattr(os, "O_NOFOLLOW", 0), 0o600)
        criados.append(inventario)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"versao": 1, "buckets": buckets_esperados,
                       "objetos": entradas}, f, ensure_ascii=False)
    except Exception:
        for arquivo in criados:
            arquivo.unlink(missing_ok=True)
        raise
    return {"destino_validado": True, "download_executado": True,
            "buckets_copiados": len(buckets_esperados),
            "objetos_copiados": len(entradas),
            "comparacao_duas_listagens": True,
            "snapshot_transacional_comprovado": False,
            "backup_completo": False, "restauracao_comprovada": False}


def main():
    p = argparse.ArgumentParser(description="HF203: cópia Storage com duas passagens")
    p.add_argument("destino")
    p.add_argument("--projeto", required=True)
    p.add_argument("--buckets", required=True)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    try:
        resultado = exportar_storage_hf199(args.projeto, args.buckets.split(","),
                                           args.destino, executar=args.execute)
        ok = True
    except (ValueError, OSError):
        resultado = {"download_executado": False, "backup_completo": False,
                     "restauracao_comprovada": False, "erros": ["exportacao_invalida"]}
        ok = False
    print(json.dumps(resultado, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
