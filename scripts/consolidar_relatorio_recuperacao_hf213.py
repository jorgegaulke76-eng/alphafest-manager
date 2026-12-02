"""HF213: consolidar relatorios PRIVADOS de auditoria de recuperacao.

Agregador offline de declaracoes das HF206/208/209/210/211/212.
Nao calcula pontuacao de seguranca nem concede prontidao/autoriza restores.
Nao confia na veracidade dos arquivos fornecidos e nao publica IDs.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import stat

ETAPAS = ("hf206", "hf208", "hf209", "hf210", "hf211", "hf212")
LIMIT = 256 * 1024


def _ler_privado(path):
    p = Path(path)
    try:
        d, s = p.parent.lstat(), p.lstat()
        if (not stat.S_ISDIR(d.st_mode) or d.st_uid != os.getuid()
                or d.st_mode & 0o077 or not stat.S_ISREG(s.st_mode)
                or s.st_uid != os.getuid() or s.st_mode & 0o077
                or s.st_size > LIMIT):
            raise ValueError("entrada_nao_privada")
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            stat_fd = os.fstat(f.fileno())
            if (not stat.S_ISREG(stat_fd.st_mode) or stat_fd.st_uid != os.getuid()
                    or stat_fd.st_mode & 0o077):
                raise ValueError("entrada_nao_privada")
            raw = f.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("entrada_grande")
        doc = json.loads(raw)
        if not isinstance(doc, dict):
            raise ValueError("entrada_invalida")
        return doc
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("entrada_invalida") from exc


def _nonnegative_int(value):
    return type(value) is int and 0 <= value <= 100000000


def _validar(etapa, doc):
    if etapa == "hf206":
        if (doc.get("inventarios_comparados") is not True
                or not _nonnegative_int(doc.get("lacunas"))
                or not _nonnegative_int(doc.get("dominios_sem_escopo"))):
            raise ValueError("hf206_invalido")
        blockers = doc["lacunas"] + doc["dominios_sem_escopo"]
        resumo = {"lacunas": doc["lacunas"],
                  "dominios_sem_escopo": doc["dominios_sem_escopo"]}
    elif etapa == "hf208":
        if (doc.get("inventarios_comparados") is not True
                or any(not _nonnegative_int(doc.get(k)) for k in (
                    "ausentes", "extras", "divergentes", "objetos_esperados"))):
            raise ValueError("hf208_invalido")
        blockers = doc["ausentes"] + doc["extras"] + doc["divergentes"]
        resumo = {k: doc[k] for k in ("ausentes", "extras", "divergentes")}
    elif etapa == "hf209":
        if (doc.get("comparacao_executada") is not True
                or type(doc.get("inventarios_declarados_estaveis")) is not bool):
            raise ValueError("hf209_invalido")
        blockers = 0 if doc["inventarios_declarados_estaveis"] else 1
        resumo = {"inventarios_declarados_estaveis":
                  doc["inventarios_declarados_estaveis"]}
    elif etapa == "hf210":
        if (doc.get("plano_conferido") is not True
                or not _nonnegative_int(doc.get("pendencias"))
                or doc["pendencias"] > 18
                or not _nonnegative_int(doc.get("controles_previstos"))
                or doc["controles_previstos"] != 18):
            raise ValueError("hf210_invalido")
        blockers = doc["pendencias"]
        resumo = {"pendencias": doc["pendencias"]}
    elif etapa == "hf211":
        if (doc.get("plano_lido") is not True
                or any(not _nonnegative_int(doc.get(k)) for k in (
                    "comprovantes_ausentes", "comprovantes_divergentes",
                    "comprovantes_extras", "pendencias_plano"))):
            raise ValueError("hf211_invalido")
        blockers = sum(doc[k] for k in (
            "comprovantes_ausentes", "comprovantes_divergentes",
            "comprovantes_extras", "pendencias_plano"))
        resumo = {k: doc[k] for k in (
            "comprovantes_ausentes", "comprovantes_divergentes",
            "comprovantes_extras", "pendencias_plano")}
    else:
        if (doc.get("assinatura_criptografica_valida") is not True
                or doc.get("chave_publica_confere_hash_fora_de_banda") is not True
                or doc.get("declaracao_vinculada_ao_manifesto") is not True
                or doc.get("projeto_snapshot_emissor_conferidos") is not True):
            raise ValueError("hf212_invalido")
        blockers = 0
        resumo = {"assinatura_criptografica_valida": True}
    # Defense-in-depth: recusar relatorio que se autodenomine autorizacao.
    for key in ("backup_completo", "restauracao_comprovada",
                "restauracao_autorizada", "autorizacao_de_restauracao",
                "restauracao_real_comprovada"):
        if key in doc and doc[key] is not False:
            raise ValueError("conclusao_insegura")
    return {"declaracao_consistente": True, "bloqueios_declarados": blockers,
            "resumo": resumo, "evidencias_auditadas": False}


def consolidar_hf213(arquivos):
    """Omissao nao vira sucesso; arquivo invalido bloqueia a agregacao."""
    if not isinstance(arquivos, dict) or set(arquivos) - set(ETAPAS):
        raise ValueError("etapa_invalida")
    etapas = {}
    for etapa in ETAPAS:
        if etapa not in arquivos:
            etapas[etapa] = {"recebido": False, "situacao": "nao_apresentado"}
            continue
        dado = _validar(etapa, _ler_privado(arquivos[etapa]))
        etapas[etapa] = {"recebido": True, "situacao": "declarado",
                         **dado}
    ausentes = [e for e in ETAPAS if not etapas[e]["recebido"]]
    declarados_com_pendencias = [
        e for e in ETAPAS if etapas[e]["recebido"] and
        etapas[e]["bloqueios_declarados"] > 0
    ]
    return {
        "relatorio_hf213_gerado": True,
        "etapas": etapas,
        "etapas_ausentes": ausentes,
        "etapas_com_pendencias_declaradas": declarados_com_pendencias,
        "evidencias_de_origem_checadas": False,
        "consistencia_do_snapshot_comprovada": False,
        "prontidao_operacional_aprovada": False,
        "restauracao_autorizada": False,
        "backup_completo": False,
        "restauracao_comprovada": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description="HF213: consolidacao local de relatorios sem autorizacao")
    for etapa in ETAPAS:
        parser.add_argument("--" + etapa, default=None)
    args = parser.parse_args()
    files = {x: getattr(args, x) for x in ETAPAS if getattr(args, x)}
    try:
        result = consolidar_hf213(files)
        ok = True
    except (ValueError, OSError, TypeError):
        result = {"relatorio_hf213_gerado": False,
                  "restauracao_autorizada": False,
                  "backup_completo": False,
                  "restauracao_comprovada": False,
                  "erros": ["relatorios_invalidos"]}
        ok = False
    print(json.dumps(result, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
