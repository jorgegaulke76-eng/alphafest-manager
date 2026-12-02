"""HF208: compara metadados Storage com bytes LOCAIS privados (sem rede).

Os inventários têm IDs opacos iguais produzidos pela mesma chave privada.
Não acessa produção, não faz upload, não certifica snapshot nem backup.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

ID = re.compile(r"^a[0-9a-f]{32}$")
SHA = re.compile(r"^[0-9a-f]{64}$")
REF = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
MAX_ITEMS = 100000
MAX_MANIFEST = 8 * 1024 * 1024


def _privado(path, *, directory=False):
    try:
        s = path.lstat()
        return (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)) \
            and s.st_uid == os.getuid() and not (s.st_mode & 0o077)
    except OSError:
        return False


def _json_privado(path):
    p = Path(path)
    if not _privado(p.parent, directory=True) or not _privado(p):
        raise ValueError("inventario_nao_privado")
    if p.stat().st_size > MAX_MANIFEST:
        raise ValueError("inventario_grande")
    fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("inventario_invalido")
        raw = f.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError("inventario_grande")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("json_invalido") from exc


def _validar(doc, *, bytes_inventory):
    if not isinstance(doc, dict) or set(doc) != {"versao", "projeto", "snapshot", "objetos"}:
        raise ValueError("campos_invalidos")
    if type(doc["versao"]) is not int or doc["versao"] != 1:
        raise ValueError("versao_invalida")
    if not isinstance(doc["projeto"], str) or not REF.fullmatch(doc["projeto"]):
        raise ValueError("projeto_invalido")
    if not isinstance(doc["snapshot"], str) or not SHA.fullmatch(doc["snapshot"]):
        raise ValueError("snapshot_invalido")
    if not isinstance(doc["objetos"], list) or len(doc["objetos"]) > MAX_ITEMS:
        raise ValueError("itens_invalidos")
    itens = {}
    for item in doc["objetos"]:
        campos = {"id", "bytes", "sha256", "arquivo"} if bytes_inventory else {"id", "bytes", "sha256"}
        if not isinstance(item, dict) or set(item) != campos:
            raise ValueError("item_invalido")
        ident, tamanho, digest = item["id"], item["bytes"], item["sha256"]
        if not isinstance(ident, str) or not ID.fullmatch(ident):
            raise ValueError("id_invalido")
        if type(tamanho) is not int or not 0 <= tamanho <= 2**63 - 1:
            raise ValueError("tamanho_invalido")
        if not isinstance(digest, str) or not SHA.fullmatch(digest):
            raise ValueError("hash_invalido")
        if ident in itens:
            raise ValueError("item_duplicado")
        if bytes_inventory:
            arquivo = item["arquivo"]
            if not isinstance(arquivo, str) or not arquivo or arquivo.startswith("/"):
                raise ValueError("caminho_invalido")
            caminho = Path(arquivo)
            if any(part in ("..", ".", "") for part in caminho.parts) or len(caminho.parts) != 1:
                raise ValueError("caminho_invalido")
        itens[ident] = item
    return itens


def _sha_local(root, filename):
    path = root / filename
    if not _privado(path):
        raise ValueError("arquivo_nao_privado")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    h = hashlib.sha256()
    count = 0
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError("arquivo_nao_privado")
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            count += len(chunk)
    return count, h.hexdigest()


def auditar_storage_hf208(meta_path, bytes_path, arquivos_dir, *,
                          projeto_esperado, snapshot_esperado):
    """Faz somente leitura dos arquivos, sem divulgar IDs ou caminhos no resumo."""
    meta = _json_privado(meta_path)
    itens = _json_privado(bytes_path)
    esperado = _validar(meta, bytes_inventory=False)
    observado = _validar(itens, bytes_inventory=True)
    if not isinstance(projeto_esperado, str) or not REF.fullmatch(projeto_esperado):
        raise ValueError("projeto_invalido")
    if not isinstance(snapshot_esperado, str) or not SHA.fullmatch(snapshot_esperado):
        raise ValueError("snapshot_invalido")
    for doc in (meta, itens):
        if doc["projeto"] != projeto_esperado or doc["snapshot"] != snapshot_esperado:
            raise ValueError("identidade_divergente")
    root = Path(arquivos_dir)
    if not _privado(root, directory=True):
        raise ValueError("diretorio_nao_privado")
    if len({x["arquivo"] for x in observado.values()}) != len(observado):
        raise ValueError("arquivo_reutilizado")
    matches = expected_missing = excess = different = 0
    total = 0
    for ident in esperado:
        if ident not in observado:
            expected_missing += 1
            continue
        obs = observado[ident]
        exp = esperado[ident]
        size, digest = _sha_local(root, obs["arquivo"])
        total += size
        if (size == obs["bytes"] == exp["bytes"]
                and digest == obs["sha256"] == exp["sha256"]):
            matches += 1
        else:
            different += 1
    # Inspeciona TAMBÉM os arquivos extras, nao os considera prova de cobertura.
    for ident in observado.keys() - esperado.keys():
        obs = observado[ident]
        size, digest = _sha_local(root, obs["arquivo"])
        total += size
        if size != obs["bytes"] or digest != obs["sha256"]:
            different += 1
        excess += 1
    return {
        "inventarios_comparados": True,
        "objetos_esperados": len(esperado),
        "objetos_declarados": len(observado),
        "objetos_iguais": matches,
        "ausentes": expected_missing,
        "extras": excess,
        "divergentes": different,
        "bytes_lidos_localmente": total,
        "metadados_de_origem_validados": False,
        "consistencia_transacional": False,
        "backup_completo": False,
        "restauracao_real_comprovada": False,
    }


def main():
    p = argparse.ArgumentParser(description="HF208: comparar inventarios e bytes locais")
    p.add_argument("metadados")
    p.add_argument("inventario_bytes")
    p.add_argument("diretorio_bytes")
    p.add_argument("--projeto", required=True)
    p.add_argument("--snapshot", required=True)
    a = p.parse_args()
    try:
        result = auditar_storage_hf208(
            a.metadados, a.inventario_bytes, a.diretorio_bytes,
            projeto_esperado=a.projeto, snapshot_esperado=a.snapshot)
        ok = True
    except (ValueError, OSError, TypeError):
        result = {"inventarios_comparados": False, "backup_completo": False,
                  "restauracao_real_comprovada": False,
                  "erros": ["inventarios_ou_arquivos_invalidos"]}
        ok = False
    print(json.dumps(result, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
