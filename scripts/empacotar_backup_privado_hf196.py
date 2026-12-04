"""HF196: pacote cifrado OFFLINE de exportacoes previamente produzidas.

Nao se conecta ao Supabase, nao gera dumps nem baixa objetos. Nao transforma
uma exportacao parcial em backup completo. Executa age localmente apenas com
--execute explicito, em ambiente Linux privado, sobre arquivos de entrada
regulares e privados, sem sobrescrever destino.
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

_DIGEST = re.compile(r"^[a-zA-Z0-9_-]{1,55}$")
_MAX_MANIFEST = 1024 * 1024
_MAX_INPUT = 1024 * 1024

def _dentro_arvore_git(path):
    """Proibe materiais de backup em checkout ou worktree Git.

    Resolve pais simbolicos; a entrada .git pode ser arquivo ou diretorio.
    """
    real = Path(path).resolve()
    return any((p / ".git").exists() or (p / ".git").is_symlink()
               for p in (real, *real.parents))


def _diretorios_sobrepostos(pasta_a, pasta_b):
    a, b = Path(pasta_a).resolve(), Path(pasta_b).resolve()
    return a == b or a in b.parents or b in a.parents



def _diretorio_privado(p):
    try:
        v = p.lstat()
        return stat.S_ISDIR(v.st_mode) and v.st_uid == os.getuid() and not v.st_mode & 0o077
    except OSError:
        return False


def _arquivo_privado(p):
    try:
        v = p.lstat()
        return stat.S_ISREG(v.st_mode) and v.st_uid == os.getuid() and not v.st_mode & 0o077
    except OSError:
        return False


def _hash_arquivo(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest(), p.stat().st_size


def _validar_entrada(spec, destino, recipient):
    if not isinstance(recipient, str) or not recipient.startswith("age1") or len(recipient) > 120:
        raise ValueError("destinatario_invalido")
    dst = Path(destino)
    if not _diretorio_privado(dst):
        raise ValueError("destino_inseguro_ou_nao_vazio")
    # HF256: os pacotes cifrados e o manifesto ainda revelam metadados.
    # Nunca salvar em uma pasta que possa ser publicada via Git.
    if _dentro_arvore_git(dst):
        raise ValueError("destino_em_repositorio_git")
    if any(dst.iterdir()):
        raise ValueError("destino_inseguro_ou_nao_vazio")
    if not isinstance(spec, dict) or spec.get("versao") != 1:
        raise ValueError("especificacao_invalida")
    itens = spec.get("arquivos")
    if not isinstance(itens, list) or not 2 <= len(itens) <= 1000:
        raise ValueError("escopo_invalido")
    postgres, buckets, nomes, normalizados = 0, set(), set(), []
    arquivos_fisicos = set()
    for item in itens:
        if not isinstance(item, dict) or item.get("tipo") not in ("postgres", "storage"):
            raise ValueError("tipo_invalido")
        tipo = item["tipo"]
        if not isinstance(item.get("id"), str) or not _DIGEST.fullmatch(item["id"]):
            raise ValueError("nome_invalido")
        nome = item["id"] + ".age"
        if nome in nomes:
            raise ValueError("nome_duplicado")
        nomes.add(nome)
        path = item.get("arquivo_local")
        if not isinstance(path, str) or not path:
            raise ValueError("arquivo_invalido")
        p = Path(path)
        if not _diretorio_privado(p.parent) or not _arquivo_privado(p) or p.stat().st_size == 0:
            raise ValueError("arquivo_nao_privado")
        if _dentro_arvore_git(p.parent):
            raise ValueError("origem_em_repositorio_git")
        if _diretorios_sobrepostos(p.parent, dst):
            raise ValueError("origem_destino_sobrepostos")
        # Preserva a prioridade da validacao antiga de buckets duplicados.
        # O teste de identidade fisica e uma segunda camada, nao substituto.
        if tipo == "storage":
            buck = item.get("bucket")
            if not isinstance(buck, str) or not buck.strip() or buck in buckets:
                raise ValueError("bucket_invalido")
        # Dois nomes distintos podem apontar ao MESMO inode via hardlink.
        # Isso poderia atribuir indevidamente o mesmo conteúdo a PostgreSQL
        # e Storage, criando falsa impressão de cobertura.
        st = p.stat()
        identidade_fisica = (st.st_dev, st.st_ino)
        if identidade_fisica in arquivos_fisicos:
            raise ValueError("arquivo_fisico_duplicado")
        arquivos_fisicos.add(identidade_fisica)
        if tipo == "postgres":
            postgres += 1
            if type(item.get("app_data_rows")) is not int or item["app_data_rows"] < 0:
                raise ValueError("contagem_invalida")
            meta = {"app_data_rows": item["app_data_rows"]}
        else:
            buck = item.get("bucket")
            if not isinstance(buck, str) or not buck.strip() or buck in buckets:
                raise ValueError("bucket_invalido")
            buckets.add(buck)
            if type(item.get("objetos")) is not int or item["objetos"] < 0:
                raise ValueError("contagem_invalida")
            meta = {"bucket": buck, "objetos": item["objetos"]}
        normalizados.append((p, tipo, nome, meta))
    if postgres != 1 or not buckets:
        raise ValueError("postgres_ou_storage_ausente")
    return normalizados


def empacotar_hf196(spec, destino, recipient, *, executar=False, runner=None):
    """Se executar=False, valida escopo e nao cria arquivos.

    Runner deve chamar o age REAL em privado. Testes usam runner ficticio
    e nao constituem teste da criptografia.
    """
    normalizados = _validar_entrada(spec, destino, recipient)
    if not executar:
        return {"escopo_local_valido": True, "pacote_criado": False,
                "restauracao_comprovada": False, "arquivos_previstos": len(normalizados)}
    if shutil.which("age") is None and runner is None:
        raise ValueError("age_indisponivel")
    dst = Path(destino)
    runner = subprocess.run if runner is None else runner
    criados = []
    manifest = []
    try:
        for origem, tipo, nome, meta in normalizados:
            saida = dst / nome
            # Precriar arquivo exclusivo; age escreve por stdout em um fd
            # pertencente ao processo, com permissao 0600 e sem paths no argv.
            fd = os.open(saida, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            criados.append(saida)
            with os.fdopen(fd, "wb") as arq:
                with origem.open("rb") as fonte:
                    result = runner(
                        ["age", "--encrypt", "-r", recipient],
                        stdin=fonte, stdout=arq, stderr=subprocess.DEVNULL,
                        check=False,
                    )
                if result.returncode != 0:
                    raise ValueError("falha_na_cifragem")
            sha, tamanho = _hash_arquivo(saida)
            if tamanho == 0:
                raise ValueError("saida_vazia")
            manifest.append({"tipo": tipo, "arquivo": nome, "bytes": tamanho,
                             "sha256": sha, **meta})
        manifesto = dst / "manifesto.json"
        payload = json.dumps({"versao": 1, "arquivos": manifest},
                             ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(payload) > _MAX_MANIFEST:
            raise ValueError("manifesto_grande_demais")
        fd = os.open(manifesto, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        criados.append(manifesto)
        with os.fdopen(fd, "wb") as arquivo:
            arquivo.write(payload)
    except Exception:
        # Limpa APENAS novos arquivos deste processo, nunca entradas preexistentes.
        for p in criados:
            p.unlink(missing_ok=True)
        raise
    return {"escopo_local_valido": True, "pacote_criado": True,
            "autenticidade_manifesto_comprovada": False,
            "restauracao_comprovada": False, "arquivos_cifrados": len(manifest)}


def main():
    p = argparse.ArgumentParser(description="HF196: empacota exportacoes privadas, sem consultar Supabase")
    p.add_argument("especificacao")
    p.add_argument("destino")
    p.add_argument("--execute", action="store_true", help="Autoriza a cifragem LOCAL")
    args = p.parse_args()
    try:
        entrada = Path(args.especificacao)
        if not _diretorio_privado(entrada.parent) or not _arquivo_privado(entrada) or entrada.stat().st_size > _MAX_INPUT:
            raise ValueError("especificacao_nao_privada")
        if _dentro_arvore_git(entrada.parent):
            raise ValueError("especificacao_em_repositorio_git")
        dados = json.loads(entrada.read_text(encoding="utf-8"))
        recipient = os.environ.get("ALPHAFEST_BACKUP_AGE_RECIPIENT", "")
        resultado = empacotar_hf196(dados, args.destino, recipient, executar=args.execute)
        ok = resultado["escopo_local_valido"]
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError):
        resultado = {"escopo_local_valido": False, "pacote_criado": False,
                     "restauracao_comprovada": False, "erros": ["entrada_ou_execucao_invalida"]}
        ok = False
    print(json.dumps(resultado, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
