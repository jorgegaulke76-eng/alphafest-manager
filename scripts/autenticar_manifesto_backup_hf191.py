"""HF191: autenticacao offline de manifesto de backup por HMAC-SHA256.

A chave secreta vive SOMENTE no executor privado (variavel de ambiente);
nunca e gravada no manifesto ou GitHub. A autenticao nao prova restauracao.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path

from verificar_pacote_backup_hf190 import verificar_pacote_hf190


_ENV = "ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX"


def _chave_externa():
    segredo = os.environ.get(_ENV, "")
    if len(segredo) != 64:
        raise ValueError("Chave externa HMAC de 32 bytes ausente ou invalida.")
    try:
        return bytes.fromhex(segredo)
    except ValueError as exc:
        raise ValueError("Chave externa HMAC invalida.") from exc


def autenticar_manifesto_hf191(diretorio, chave, *, assinar=False):
    """Confere MAC de bytes brutos do manifesto, sem dados privados no retorno.

    Se assinar=True, grava somente o MAC hexadecimal ao lado do manifesto.
    A assinatura precisa ocorrer exclusivamente no executor de origem confiavel.
    """
    pasta = Path(diretorio)
    if not isinstance(chave, bytes) or len(chave) != 32:
        raise ValueError("Chave HMAC invalida; exige 32 bytes independentes.")
    manifesto = pasta / "manifesto.json"
    assinatura = pasta / "manifesto.hmac"
    if (not pasta.is_dir() or pasta.is_symlink()
            or not manifesto.is_file() or manifesto.is_symlink()
            or manifesto.stat().st_size > 1024 * 1024):
        return {"autenticado": False, "motivo": "manifesto_ausente_ou_invalido"}
    if assinatura.is_symlink():
        return {"autenticado": False, "motivo": "assinatura_link_inseguro"}
    try:
        conteudo = manifesto.read_bytes()
        esperado = hmac.new(chave, conteudo, hashlib.sha256).hexdigest()
        if assinar:
            if assinatura.exists():
                return {"autenticado": False, "motivo": "assinatura_ja_existe"}
            with assinatura.open("x", encoding="ascii") as saida:
                saida.write(esperado + "\n")
            return {"autenticado": True, "motivo": "assinatura_criada"}
        if not assinatura.is_file() or assinatura.stat().st_size > 128:
            return {"autenticado": False, "motivo": "assinatura_ausente_ou_invalida"}
        lida = assinatura.read_text(encoding="ascii").strip()
        if len(lida) != 64 or any(c not in "0123456789abcdef" for c in lida):
            return {"autenticado": False, "motivo": "assinatura_invalida"}
        return {"autenticado": hmac.compare_digest(lida, esperado),
                "motivo": "ok" if hmac.compare_digest(lida, esperado) else "autenticacao_falhou"}
    except (OSError, UnicodeError):
        return {"autenticado": False, "motivo": "falha_de_leitura"}


def verificar_backup_autenticado_hf191(diretorio, chave, *, buckets, objetos, app_rows):
    """Exige manifesto autenticado ANTES de aceitar validacao local HF190."""
    mac = autenticar_manifesto_hf191(diretorio, chave)
    if not mac["autenticado"]:
        return {"integridade_local_autenticada": False, "manifesto_autenticado": False,
                "restauracao_comprovada": False, "erros": [mac["motivo"]]}
    integridade = verificar_pacote_hf190(
        diretorio, buckets_esperados=buckets, objetos_esperados=objetos,
        app_rows_esperadas=app_rows,
    )
    return {"integridade_local_autenticada": integridade["integros"],
            "manifesto_autenticado": True, "restauracao_comprovada": False,
            "erros": integridade["erros"]}


def main():
    parser = argparse.ArgumentParser(description="HF191: HMAC de manifesto; nao comprova restauracao")
    parser.add_argument("modo", choices=("assinar", "verificar"))
    parser.add_argument("diretorio")
    parser.add_argument("--buckets", type=int)
    parser.add_argument("--objetos", type=int)
    parser.add_argument("--app-rows", type=int)
    args = parser.parse_args()
    try:
        chave = _chave_externa()
        if args.modo == "assinar":
            r = autenticar_manifesto_hf191(args.diretorio, chave, assinar=True)
            passou = r["autenticado"]
        else:
            if any(v is None for v in (args.buckets, args.objetos, args.app_rows)):
                parser.error("Verificacao exige --buckets, --objetos e --app-rows")
            r = verificar_backup_autenticado_hf191(
                args.diretorio, chave, buckets=args.buckets,
                objetos=args.objetos, app_rows=args.app_rows,
            )
            passou = r["integridade_local_autenticada"]
    except ValueError:
        r = {"erro": "parametros_ou_chave_invalidos", "restauracao_comprovada": False}
        passou = False
    print(json.dumps(r, sort_keys=True))
    return 0 if passou else 1


if __name__ == "__main__":
    raise SystemExit(main())
