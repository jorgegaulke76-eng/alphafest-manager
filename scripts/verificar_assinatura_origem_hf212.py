"""HF212: verifica assinatura criptografica e vinculo de um manifesto privado.

Verificacao LOCAL e opt-in de declaracao assinada Ed25519, vinculada a um
manifesto HF211, projeto e snapshot. Assinatura indica posse da chave
privada, nao veracidade dos dados nem que a chave pertence a origem.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

HEX = re.compile(r"^[0-9a-f]{64}$")
PROJECT = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
ISSUER = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
MAX_DECL = 16 * 1024
MAX_MANIFEST = 256 * 1024
MAX_PUB = 4096
SIG_SIZE = 64


def _read_private(path, max_bytes):
    p = Path(path)
    try:
        st_dir, st = p.parent.lstat(), p.lstat()
        if (not stat.S_ISDIR(st_dir.st_mode) or st_dir.st_uid != os.getuid()
                or st_dir.st_mode & 0o077 or not stat.S_ISREG(st.st_mode)
                or st.st_uid != os.getuid() or st.st_mode & 0o077
                or st.st_size > max_bytes):
            raise ValueError("arquivo_ou_diretorio_nao_privado")
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as file:
            fstat = os.fstat(file.fileno())
            if (not stat.S_ISREG(fstat.st_mode) or fstat.st_uid != os.getuid()
                    or fstat.st_mode & 0o077):
                raise ValueError("arquivo_nao_privado")
            data = file.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("arquivo_grande")
        return data
    except OSError as exc:
        raise ValueError("arquivo_inacessivel") from exc


def _json_bytes(raw):
    try:
        return json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise ValueError("json_invalido") from exc


def verificar_origem_hf212(declaracao, assinatura, chave_publica, manifesto, *,
                          projeto, snapshot, emissor, chave_sha256, runner=None):
    """Verifica assinatura/manifesto com chave pinada. Nao executa restore."""
    if not isinstance(projeto, str) or not PROJECT.fullmatch(projeto):
        raise ValueError("projeto_invalido")
    if not isinstance(snapshot, str) or not HEX.fullmatch(snapshot):
        raise ValueError("snapshot_invalido")
    if not isinstance(emissor, str) or not ISSUER.fullmatch(emissor):
        raise ValueError("emissor_invalido")
    if not isinstance(chave_sha256, str) or not HEX.fullmatch(chave_sha256):
        raise ValueError("chave_referencia_invalida")

    decl = _read_private(declaracao, MAX_DECL)
    sig = _read_private(assinatura, SIG_SIZE)
    pub = _read_private(chave_publica, MAX_PUB)
    man = _read_private(manifesto, MAX_MANIFEST)
    if len(sig) != SIG_SIZE:
        raise ValueError("assinatura_invalida")
    if not pub.startswith(b"-----BEGIN PUBLIC KEY-----\n") or not pub.rstrip().endswith(
            b"-----END PUBLIC KEY-----"):
        raise ValueError("formato_chave_invalido")
    if hashlib.sha256(pub).hexdigest() != chave_sha256:
        raise ValueError("chave_nao_confiavel")

    data = _json_bytes(decl)
    if not isinstance(data, dict) or set(data) != {
            "versao", "projeto", "snapshot", "emissor", "manifesto_sha256"}:
        raise ValueError("declaracao_invalida")
    if type(data["versao"]) is not int or data["versao"] != 1:
        raise ValueError("versao_invalida")
    if (data["projeto"], data["snapshot"], data["emissor"]) != (
            projeto, snapshot, emissor):
        raise ValueError("identidade_divergente")
    if data["manifesto_sha256"] != hashlib.sha256(man).hexdigest():
        raise ValueError("manifesto_divergente")

    m = _json_bytes(man)
    if (not isinstance(m, dict) or m.get("projeto") != projeto
            or m.get("snapshot") != snapshot):
        raise ValueError("manifesto_identidade_divergente")

    # Os caminhos sao argumentos separados; nao utiliza shell ou rede.
    execute = subprocess.run if runner is None else runner
    try:
        result = execute([
            "openssl", "pkeyutl", "-verify", "-pubin",
            "-inkey", str(chave_publica), "-sigfile", str(assinatura),
            "-rawin", "-in", str(declaracao)
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=False, timeout=12)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("verificacao_assinatura_falhou") from exc
    if result.returncode != 0:
        raise ValueError("assinatura_nao_confere")
    return {
        "assinatura_criptografica_valida": True,
        "chave_publica_confere_hash_fora_de_banda": True,
        "declaracao_vinculada_ao_manifesto": True,
        "projeto_snapshot_emissor_conferidos": True,
        # Possuir uma chave nao prova quem a controla nem o conteudo do backup.
        "identidade_real_emissor_comprovada": False,
        "conteudo_semantico_validado": False,
        "backup_completo": False,
        "restauracao_autorizada": False,
        "restauracao_comprovada": False,
    }


def main():
    parser = argparse.ArgumentParser(description="HF212: verificar assinatura offline")
    for name in ("declaracao", "assinatura", "chave_publica", "manifesto"):
        parser.add_argument(name)
    for name in ("projeto", "snapshot", "emissor", "chave_sha256"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    try:
        out = verificar_origem_hf212(
            args.declaracao, args.assinatura, args.chave_publica, args.manifesto,
            projeto=args.projeto, snapshot=args.snapshot, emissor=args.emissor,
            chave_sha256=args.chave_sha256)
        good = True
    except (ValueError, TypeError, OSError):
        out = {"assinatura_criptografica_valida": False,
               "backup_completo": False, "restauracao_autorizada": False,
               "restauracao_comprovada": False,
               "erros": ["declaracao_assinatura_ou_manifesto_invalido"]}
        good = False
    print(json.dumps(out, sort_keys=True))
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
