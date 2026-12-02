"""HF210: plano de prontidao de restauracao em homologacao PRIVADA.

Somente valida declaracoes locais e aponta bloqueios. Nao executa comandos,
nao acessa bancos, nao comprova origem dos comprovantes e nao autoriza restore.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat

_CONTROLES = (
    "isolamento_destino",
    "sem_credenciais_producao",
    "autorizacao_operacional",
    "escopo_dados_aplicacao",
    "usuarios_auth",
    "politicas_rls",
    "roles_grants",
    "funcoes_extensoes",
    "metadados_storage",
    "bytes_storage",
    "configuracoes_integracoes",
    "chaves_geridas_privadamente",
    "snapshot_consistente",
    "verificacao_integridade",
    "procedimento_restauracao",
    "validacao_funcional",
    "plano_rollback",
    "descarte_seguro",
)
_RE = re.compile(r"^[0-9a-f]{64}$")
_PROJECT = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
_MAX = 256 * 1024


def _ler(path):
    p = Path(path)
    try:
        a, b = p.parent.lstat(), p.lstat()
        if (not stat.S_ISDIR(a.st_mode) or a.st_uid != os.getuid() or a.st_mode & 0o077
                or not stat.S_ISREG(b.st_mode) or b.st_uid != os.getuid()
                or b.st_mode & 0o077 or b.st_size > _MAX):
            raise ValueError("plano_nao_privado")
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            s = os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_mode & 0o077:
                raise ValueError("plano_nao_privado")
            blob = f.read(_MAX + 1)
        if len(blob) > _MAX:
            raise ValueError("plano_grande")
        return json.loads(blob)
    except (OSError, UnicodeError, json.JSONDecodeError) as err:
        raise ValueError("plano_invalido") from err


def avaliar_prontidao_hf210(arquivo, *, projeto, snapshot):
    """Relatorio de lacunas de documentacao, NUNCA autorizacao para restaurar."""
    if not isinstance(projeto, str) or not _PROJECT.fullmatch(projeto):
        raise ValueError("projeto_invalido")
    if not isinstance(snapshot, str) or not _RE.fullmatch(snapshot):
        raise ValueError("snapshot_invalido")
    data = _ler(arquivo)
    if not isinstance(data, dict) or set(data) != {
            "versao", "projeto", "snapshot", "ambiente", "controles"}:
        raise ValueError("campos_invalidos")
    if type(data["versao"]) is not int or data["versao"] != 1:
        raise ValueError("versao_invalida")
    if (data["projeto"] != projeto or data["snapshot"] != snapshot
            or data["ambiente"] != "homologacao_isolada"):
        raise ValueError("identidade_ou_ambiente_invalido")
    controles = data["controles"]
    if not isinstance(controles, list) or len(controles) > len(_CONTROLES):
        raise ValueError("controles_invalidos")
    vistos = {}
    for item in controles:
        if not isinstance(item, dict) or set(item) != {"controle", "estado", "evidencia_sha256"}:
            raise ValueError("item_invalido")
        nome = item["controle"]
        if not isinstance(nome, str) or nome not in _CONTROLES:
            raise ValueError("controle_desconhecido")
        if nome in vistos:
            raise ValueError("controle_duplicado")
        if item["estado"] not in ("pendente", "declarado"):
            raise ValueError("estado_invalido")
        sha = item["evidencia_sha256"]
        if sha is not None and (not isinstance(sha, str) or not _RE.fullmatch(sha)):
            raise ValueError("hash_invalido")
        if item["estado"] == "declarado" and sha is None:
            raise ValueError("evidencia_ausente")
        vistos[nome] = item
    pendentes = [key for key in _CONTROLES if key not in vistos
                 or vistos[key]["estado"] != "declarado"]
    declarados = [key for key in _CONTROLES if key in vistos
                  and vistos[key]["estado"] == "declarado"]
    return {
        "plano_conferido": True,
        "controles_previstos": len(_CONTROLES),
        "controles_declarados": len(declarados),
        "pendentes": pendentes,
        "pendencias": len(pendentes),
        "evidencias_verificadas_independentemente": False,
        "autorizacao_de_restauracao": False,
        "homologacao_executada": False,
        "restauracao_comprovada": False,
        "backup_completo": False,
    }


def main():
    p = argparse.ArgumentParser(description="HF210: checklist sem restauracao")
    p.add_argument("plano")
    p.add_argument("--projeto", required=True)
    p.add_argument("--snapshot", required=True)
    args = p.parse_args()
    try:
        result = avaliar_prontidao_hf210(args.plano, projeto=args.projeto,
                                        snapshot=args.snapshot)
        ok = True
    except (ValueError, OSError, TypeError):
        result = {"plano_conferido": False, "autorizacao_de_restauracao": False,
                  "restauracao_comprovada": False, "backup_completo": False,
                  "erros": ["plano_invalido"]}
        ok = False
    print(json.dumps(result, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
