"""HF199: backup local de OBJETOS Storage via endpoint S3, executor privado.

Execucao desativada por padrao. Nao guarda credenciais no codigo.
Use somente em host privado com AWS CLI configurado em ambiente seguro.
Nao equivale a backup externo nem a restauracao validada.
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


def exportar_storage_hf199(projeto, buckets_esperados, destino, *, executar=False,
                          executor=None, env=None):
    """Lista bucket por bucket e baixa cada arquivo real com controle de tamanho.

    Requer que a referencia do projeto e os buckets tenham sido validados
    independentemente. Nao presume consistencia temporal de objetos mutaveis.
    """
    env = os.environ if env is None else env
    if not isinstance(projeto, str) or not _REF.fullmatch(projeto):
        raise ValueError("referencia_invalida")
    if (not isinstance(buckets_esperados, list) or not buckets_esperados
            or len(buckets_esperados) != len(set(buckets_esperados))
            or any(not isinstance(v, str) or not _BUCKET.fullmatch(v) for v in buckets_esperados)):
        raise ValueError("buckets_invalidos")
    pasta = Path(destino)
    if not _privado(pasta) or any(pasta.iterdir()):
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
    criados = []
    entradas = []
    try:
        encontrados = _cli([*base, "list-buckets", "--no-cli-pager"], executor=executor)
        lista = encontrados.get("Buckets")
        if not isinstance(lista, list) or any(not isinstance(b, dict) or not isinstance(b.get("Name"), str) for b in lista):
            raise ValueError("buckets_nao_listados")
        reais = {v["Name"] for v in lista}
        if len(lista) != len(reais) or reais != set(buckets_esperados):
            raise ValueError("cobertura_buckets_divergente")
        vistos = set()
        for bucket in buckets_esperados:
            token = None
            tokens = set()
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
                    if (not isinstance(item, dict) or not isinstance(item.get("Key"), str)
                            or not item["Key"] or type(item.get("Size")) is not int
                            or item["Size"] < 0):
                        raise ValueError("objeto_invalido")
                    chave = item["Key"]
                    identidade = (bucket, chave)
                    if identidade in vistos:
                        raise ValueError("objeto_duplicado")
                    vistos.add(identidade)
                    if len(vistos) > _MAX_OBJECTS:
                        raise ValueError("objetos_demais")
                    nome = hashlib.sha256((bucket + "\0" + chave).encode("utf-8")).hexdigest() + ".bin"
                    arquivo = pasta / nome
                    fd = os.open(arquivo, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    os.close(fd)
                    criados.append(arquivo)
                    resposta = _cli([*base, "get-object", "--bucket", bucket, "--key",
                                    chave, str(arquivo), "--no-cli-pager"], executor=executor)
                    tamanho = arquivo.stat().st_size
                    if (tamanho != item["Size"] or type(resposta.get("ContentLength")) is not int
                            or resposta["ContentLength"] != tamanho):
                        raise ValueError("tamanho_divergente")
                    sha = hashlib.sha256()
                    with arquivo.open("rb") as f:
                        for bloco in iter(lambda: f.read(1024 * 1024), b""):
                            sha.update(bloco)
                    entradas.append({"bucket": bucket, "nome": chave,
                                     "arquivo_local": str(arquivo), "bytes": tamanho,
                                     "sha256": sha.hexdigest()})
                if not pagina["IsTruncated"]:
                    break
                seguinte = pagina.get("NextContinuationToken")
                if not isinstance(seguinte, str) or not seguinte or seguinte in tokens:
                    raise ValueError("token_paginacao_invalido")
                tokens.add(seguinte)
                token = seguinte
        inventario = pasta / "inventario_storage.json"
        fd = os.open(inventario, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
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
            "backup_completo": False, "restauracao_comprovada": False}


def main():
    p = argparse.ArgumentParser(description="HF199: exportar objetos Storage em ambiente privado")
    p.add_argument("destino")
    p.add_argument("--projeto", required=True)
    p.add_argument("--buckets", required=True, help="Nomes esperados separados por virgulas")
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
