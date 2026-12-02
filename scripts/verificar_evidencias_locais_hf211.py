"""HF211: valida bytes reais de comprovantes PRIVADOS do plano HF210.

Nao autentica a origem dos comprovantes, nao acessa rede e jamais autoriza
restauracao. Hash nao constitui assinatura, atestado de identidade ou backup.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat

ROOT = Path(__file__).resolve().parent
HF210 = ROOT / "avaliar_prontidao_homologacao_hf210.py"
spec = importlib.util.spec_from_file_location("hf210", HF210)
hf210 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf210)

HEX = re.compile(r"^[a-f0-9]{64}$")
FILE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$")
MAX_MANIFEST = 256 * 1024
MAX_EVIDENCE = 32 * 1024 * 1024


def _private(path, directory=False):
    try:
        s = path.lstat()
        typ = stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)
        return bool(typ and s.st_uid == os.getuid() and not s.st_mode & 0o077)
    except OSError:
        return False


def _open_private(path):
    if not _private(path.parent, directory=True) or not _private(path):
        raise ValueError("arquivo_ou_pasta_nao_privada")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    handle = os.fdopen(fd, "rb")
    st = os.fstat(handle.fileno())
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        handle.close()
        raise ValueError("arquivo_nao_privado")
    return handle, st.st_size


def _read_json(path):
    with _open_private(Path(path))[0] as f:
        raw = f.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError("manifesto_grande")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("json_invalido") from exc


def _parse_manifest(doc, projeto, snapshot):
    if not isinstance(doc, dict) or set(doc) != {
            "versao", "projeto", "snapshot", "arquivos"}:
        raise ValueError("manifesto_invalido")
    if type(doc["versao"]) is not int or doc["versao"] != 1:
        raise ValueError("versao_invalida")
    if doc["projeto"] != projeto or doc["snapshot"] != snapshot:
        raise ValueError("identidade_divergente")
    if not isinstance(doc["arquivos"], list) or len(doc["arquivos"]) > len(hf210._CONTROLES):
        raise ValueError("itens_invalidos")
    found, paths = {}, set()
    for item in doc["arquivos"]:
        if not isinstance(item, dict) or set(item) != {
                "controle", "arquivo", "sha256"}:
            raise ValueError("item_invalido")
        name, filename, digest = item["controle"], item["arquivo"], item["sha256"]
        if not isinstance(name, str) or name not in hf210._CONTROLES:
            raise ValueError("controle_invalido")
        if not isinstance(filename, str) or not FILE.fullmatch(filename) or filename in (".", ".."):
            raise ValueError("caminho_invalido")
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError("hash_invalido")
        if name in found or filename in paths:
            raise ValueError("duplicidade")
        found[name] = (filename, digest)
        paths.add(filename)
    return found


def _hash_file(root, filename):
    path = root / filename
    with _open_private(path)[0] as f:
        statinfo = os.fstat(f.fileno())
        if statinfo.st_size > MAX_EVIDENCE:
            raise ValueError("comprovante_grande")
        h = hashlib.sha256()
        size = 0
        while True:
            block = f.read(1024 * 1024)
            if not block:
                break
            size += len(block)
            if size > MAX_EVIDENCE:
                raise ValueError("comprovante_grande")
            h.update(block)
    return h.hexdigest(), size


def verificar_evidencias_hf211(plano, manifesto, comprovantes_dir, *,
                              projeto, snapshot):
    """Confere checksum local de comprovantes do HF210, sem credenciais."""
    # HF210 recusa inventario inadequado e valida controles/identidade.
    plano_resultado = hf210.avaliar_prontidao_hf210(
        plano, projeto=projeto, snapshot=snapshot)
    plan = _read_json(plano)
    evidence = _parse_manifest(_read_json(manifesto), projeto, snapshot)
    root = Path(comprovantes_dir)
    if not _private(root, directory=True):
        raise ValueError("diretorio_nao_privado")
    declared = {
        item["controle"]: item["evidencia_sha256"] for item in plan["controles"]
        if item["estado"] == "declarado"
    }
    validos = divergentes = ausentes = extras = total_bytes = 0
    for controle, esperado in declared.items():
        if controle not in evidence:
            ausentes += 1
            continue
        filename, manifest_sha = evidence[controle]
        try:
            hash_real, size = _hash_file(root, filename)
        except (OSError, ValueError):
            divergentes += 1
            continue
        total_bytes += size
        if hash_real == manifest_sha == esperado:
            validos += 1
        else:
            divergentes += 1
    extras = len(evidence.keys() - declared.keys())
    return {
        "plano_lido": True,
        "controles_previstos": plano_resultado["controles_previstos"],
        "controles_declarados": len(declared),
        "comprovantes_validos_em_bytes": validos,
        "comprovantes_ausentes": ausentes,
        "comprovantes_divergentes": divergentes,
        "comprovantes_extras": extras,
        "bytes_verificados": total_bytes,
        "pendencias_plano": plano_resultado["pendencias"],
        # Integridade local nao verifica emissor nem veracidade da evidencia.
        "origem_autenticada": False,
        "evidencia_semantica_validada": False,
        "restauracao_autorizada": False,
        "homologacao_executada": False,
        "backup_completo": False,
        "restauracao_comprovada": False,
    }


def main():
    p = argparse.ArgumentParser(description="HF211: integridade privada dos comprovantes")
    p.add_argument("plano")
    p.add_argument("manifesto")
    p.add_argument("comprovantes_dir")
    p.add_argument("--projeto", required=True)
    p.add_argument("--snapshot", required=True)
    a = p.parse_args()
    try:
        out = verificar_evidencias_hf211(
            a.plano, a.manifesto, a.comprovantes_dir,
            projeto=a.projeto, snapshot=a.snapshot)
        ok = True
    except (ValueError, OSError, TypeError):
        out = {"plano_lido": False, "restauracao_autorizada": False,
               "backup_completo": False, "restauracao_comprovada": False,
               "erros": ["comprovantes_invalidos"]}
        ok = False
    print(json.dumps(out, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
