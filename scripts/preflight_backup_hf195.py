"""HF195: preflight local, SEM rede, da infraestrutura futura de backup.

Retorna APENAS códigos e booleanos. Nunca conecta ao Supabase nem executa
pg_dump ou outro comando. Sinaliza pré-condições locais, nao recuperação real.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
from pathlib import Path

_TOOLS = ("pg_dump", "pg_restore", "age")
_SECRETS = ("ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX",
            "ALPHAFEST_BACKUP_INVENTORY_HMAC_KEY_HEX")
_MIN_FREE_BYTES = 2 * 1024 * 1024 * 1024


def _privado(caminho):
    try:
        st = caminho.lstat()
        return (stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid()
                and st.st_mode & 0o077 == 0)
    except OSError:
        return False


def avaliar_preflight_hf195(pasta_trabalho, pasta_destino, *,
                           env=None, buscar_comando=None, disco_livre=None):
    """Informa bloqueios, sem verificar destino remoto ou dados da produção."""
    env = os.environ if env is None else env
    buscar_comando = shutil.which if buscar_comando is None else buscar_comando
    disco_livre = shutil.disk_usage if disco_livre is None else disco_livre
    erros = []
    if os.name != "posix" or not hasattr(os, "getuid"):
        erros.append("executor_posix_necessario")
    trabalho = Path(pasta_trabalho)
    destino = Path(pasta_destino)
    if not _privado(trabalho):
        erros.append("trabalho_nao_privado")
    if not _privado(destino):
        erros.append("destino_nao_privado")
    # Rejeita mesmo destino e pastas aninhadas; a outra copia deve estar
    # separada, o que ainda exige validação administrativa.
    try:
        a, d = trabalho.resolve(strict=True), destino.resolve(strict=True)
        if a == d or a in d.parents or d in a.parents:
            erros.append("destino_nao_separado")
    except (OSError, RuntimeError):
        erros.append("caminho_nao_resolvido")
    for comando in _TOOLS:
        if not buscar_comando(comando):
            erros.append("ferramenta_ausente_" + comando)
    for nome in _SECRETS:
        valor = env.get(nome)
        # Conferencia apenas de formato, nunca registrar valores.
        if (not isinstance(valor, str) or len(valor) != 64
                or any(c not in "0123456789abcdefABCDEF" for c in valor)):
            erros.append("segredo_ausente_ou_invalido_" + nome.removeprefix("ALPHAFEST_BACKUP_"))
    if _privado(trabalho):
        try:
            if disco_livre(trabalho).free < _MIN_FREE_BYTES:
                erros.append("espaco_local_insuficiente")
        except OSError:
            erros.append("espaco_local_desconhecido")
    # Estes controles dependem de verificação real independente e NÃO são
    # inferíveis de nomes de pastas, variáveis de ambiente ou ferramentas.
    pendentes = [
        "destino_externo_independente_nao_comprovado",
        "credenciais_supabase_minimo_privilegio_nao_verificadas",
        "versoes_de_ferramentas_nao_validadas",
        "escopo_postgres_storage_nao_testado",
        "cifragem_e_chaves_de_recuperacao_nao_testadas",
        "retencao_e_protecao_exclusao_nao_verificadas",
        "restauracao_isolada_nao_comprovada",
    ]
    return {
        "requisitos_locais_ok": not erros,
        "backup_autorizado": False,
        "backup_executado": False,
        "restauracao_comprovada": False,
        "bloqueios_locais": sorted(set(erros)),
        "pendencias_operacionais": pendentes,
    }


def main():
    p = argparse.ArgumentParser(description="HF195: preflight SOMENTE local; não executa backup")
    p.add_argument("pasta_trabalho")
    p.add_argument("pasta_destino")
    args = p.parse_args()
    r = avaliar_preflight_hf195(args.pasta_trabalho, args.pasta_destino)
    print(json.dumps(r, sort_keys=True))
    return 0 if r["requisitos_locais_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
