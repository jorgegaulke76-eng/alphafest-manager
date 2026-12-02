"""HF206 — auditoria offline de COBERTURA de recuperação, sem acessar produção.

Compara um inventário esperado ao inventário de evidências locais, por ID
opaco e hash, sem imprimir nomes ou conteúdo. Não concede selo de backup.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

# O inventário esperado deve ser produzido por operador privado e auditado,
# nunca inferido somente de arquivos presentes num backup potencialmente parcial.
DOMINIOS = (
    "dados_aplicacao",
    "auth_usuarios",
    "auth_politicas",
    "storage_metadados",
    "storage_bytes",
    "rls_permissoes",
    "roles_grants",
    "funcoes_triggers_extensoes",
    "edge_functions",
    "configuracoes_segredos",
    "integracoes_externas",
    "migrations_codigo",
    "consistencia_temporal",
    "destino_externo",
    "restauracao_homologacao",
)
MAX_JSON = 4 * 1024 * 1024
MAX_ITENS = 100000
ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
HASH = re.compile(r"^[0-9a-f]{64}$")


def _ler_privado(path):
    p = Path(path)
    try:
        dir_stat, st = p.parent.lstat(), p.lstat()
        if (not stat.S_ISDIR(dir_stat.st_mode)
                or dir_stat.st_uid != os.getuid()
                or dir_stat.st_mode & 0o077
                or not stat.S_ISREG(st.st_mode)
                or st.st_uid != os.getuid()
                or st.st_mode & 0o077):
            raise ValueError("arquivo_ou_pasta_nao_privada")
        if st.st_size > MAX_JSON:
            raise ValueError("inventario_grande")
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            atual = os.fstat(f.fileno())
            if (not stat.S_ISREG(atual.st_mode) or atual.st_uid != os.getuid()
                    or atual.st_mode & 0o077):
                raise ValueError("arquivo_nao_privado")
            raw = f.read(MAX_JSON + 1)
        if len(raw) > MAX_JSON:
            raise ValueError("inventario_grande")
        return json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("inventario_ilegivel") from exc


def _validar(doc, *, evidencia):
    if not isinstance(doc, dict) or doc.get("versao") != 1:
        raise ValueError("formato_invalido")
    if set(doc) != {"versao", "projeto", "snapshot", "itens"}:
        raise ValueError("campos_invalidos")
    if not isinstance(doc["projeto"], str) or not ID.fullmatch(doc["projeto"]):
        raise ValueError("projeto_invalido")
    if not isinstance(doc["snapshot"], str) or not HASH.fullmatch(doc["snapshot"]):
        raise ValueError("snapshot_invalido")
    itens = doc["itens"]
    if not isinstance(itens, list) or len(itens) > MAX_ITENS:
        raise ValueError("itens_invalidos")
    normalizados = {}
    for it in itens:
        if not isinstance(it, dict):
            raise ValueError("item_invalido")
        campos = {"dominio", "id", "sha256"} if evidencia else {"dominio", "id"}
        if set(it) != campos:
            raise ValueError("campos_item_invalidos")
        dominio, chave = it.get("dominio"), it.get("id")
        if dominio not in DOMINIOS or not isinstance(chave, str) or not ID.fullmatch(chave):
            raise ValueError("dominio_ou_id_invalidos")
        k = (dominio, chave)
        if k in normalizados:
            raise ValueError("item_duplicado")
        if evidencia and (not isinstance(it["sha256"], str)
                         or not HASH.fullmatch(it["sha256"])):
            raise ValueError("hash_invalido")
        normalizados[k] = it.get("sha256") if evidencia else True
    return normalizados


def auditar_cobertura_hf206(esperado, evidencias, *, projeto_esperado,
                            snapshot_esperado):
    """Audita a correspondência formal de inventários, nunca veracidade da fonte.

    Evidência=SHA declarado no inventário, NÃO verificação do arquivo real.
    Relatório omite nomes e hash de itens para não vazar informações.
    """
    if not isinstance(projeto_esperado, str) or not ID.fullmatch(projeto_esperado):
        raise ValueError("projeto_invalido")
    if not isinstance(snapshot_esperado, str) or not HASH.fullmatch(snapshot_esperado):
        raise ValueError("snapshot_invalido")
    exp, ev = _ler_privado(esperado), _ler_privado(evidencias)
    for doc in (exp, ev):
        if (doc.get("projeto") != projeto_esperado or
                doc.get("snapshot") != snapshot_esperado):
            raise ValueError("identidade_divergente")
    e = _validar(exp, evidencia=False)
    v = _validar(ev, evidencia=True)
    por_dominio = {}
    for dominio in DOMINIOS:
        esk = {k for k in e if k[0] == dominio}
        evi = {k for k in v if k[0] == dominio}
        presentes = len(esk & evi)
        por_dominio[dominio] = {
            "esperados": len(esk), "evidencias_declaradas": presentes,
            "ausentes": len(esk - evi),
            "extras": len(evi - esk),
            "inventario_definido": bool(esk),
            "verificacao_independente": False,
        }
    return {
        "inventarios_comparados": True,
        "dominios": por_dominio,
        "itens_esperados": len(e),
        "evidencias_declaradas": len(v),
        "lacunas": sum(d["ausentes"] for d in por_dominio.values()),
        "evidencias_extras": sum(d["extras"] for d in por_dominio.values()),
        "dominios_sem_escopo": sum(not d["inventario_definido"] for d in por_dominio.values()),
        # Não confundir declaração de cobertura com bytes restauráveis.
        "origem_auditada": False,
        "cobertura_integral_comprovada": False,
        "backup_completo": False,
        "restauracao_comprovada": False,
    }


def main():
    cli = argparse.ArgumentParser(description="HF206: inventários privados de cobertura, sem rede")
    cli.add_argument("inventario_esperado")
    cli.add_argument("inventario_evidencias")
    cli.add_argument("--projeto", required=True)
    cli.add_argument("--snapshot", required=True)
    args = cli.parse_args()
    try:
        dados = auditar_cobertura_hf206(
            args.inventario_esperado, args.inventario_evidencias,
            projeto_esperado=args.projeto, snapshot_esperado=args.snapshot)
        ok = True
    except (ValueError, OSError, TypeError):
        dados = {"inventarios_comparados": False, "backup_completo": False,
                 "restauracao_comprovada": False, "erros": ["inventarios_invalidos"]}
        ok = False
    print(json.dumps(dados, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
