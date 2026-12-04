"""HF198: exportacao SQL parcial via CLI Supabase em executor privado.

Somente com --execute explicito. Nao exporta bytes do Storage, nem considera
os dumps de aplicacao como recuperacao integral do Supabase.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess

_REF = re.compile(r"^[a-z0-9]{20}$")
_FILES = (
    ("roles.sql", ["--role-only"]),
    ("schema.sql", []),
    ("data.sql", ["--data-only", "--use-copy"]),
)


def _private_dir(p):
    try:
        s = p.lstat()
        return stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid() and s.st_mode & 0o077 == 0
    except OSError:
        return False


def exportar_sql_hf198(workspace, destino, *, projeto_esperado, executar=False, runner=None):
    """Exporta 3 componentes SQL somente do projeto vinculado e conferido.

    Nunca aceita URL ou senha por argumento ou as imprime no resultado.
    runner injetado serve SOMENTE aos testes sintéticos.
    """
    work, out = Path(workspace), Path(destino)
    if not _private_dir(work) or not _private_dir(out):
        raise ValueError("diretorio_nao_privado_ou_destino_ocupado")
    work_real, out_real = work.resolve(), out.resolve()
    # HF253: bloquear destinos dentro do workspace E pais do workspace.
    # Na verificacao anterior, os caminhos estavam invertidos, permitindo
    # gravar dumps de banco na arvore de codigo, inclusive em repositorio Git.
    if (work_real == out_real or work_real in out_real.parents
            or out_real in work_real.parents):
        raise ValueError("destino_sobrepoe_workspace")
    # Mesmo um diretorio 0700 nao e destino seguro dentro de um repositorio.
    if any((parent / ".git").exists() for parent in (out_real, *out_real.parents)):
        raise ValueError("destino_em_repositorio_git")
    if any(out.iterdir()):
        raise ValueError("diretorio_nao_privado_ou_destino_ocupado")
    if not isinstance(projeto_esperado, str) or not _REF.fullmatch(projeto_esperado):
        raise ValueError("referencia_invalida")
    ref = work / "supabase" / ".temp" / "project-ref"
    if ref.is_symlink() or not ref.is_file() or ref.stat().st_size > 100:
        raise ValueError("vinculo_ausente")
    if ref.read_text(encoding="ascii").strip() != projeto_esperado:
        raise ValueError("projeto_incorreto")
    if not executar:
        return {"vinculo_conferido": True, "exportacao_executada": False,
                "escopo": "sql_aplicacao_parcial", "backup_completo": False,
                "restauracao_comprovada": False}
    if runner is None and shutil.which("supabase") is None:
        raise ValueError("cli_ausente")
    runner = subprocess.run if runner is None else runner
    criados = []
    try:
        for nome, flags in _FILES:
            saida = out / nome
            # O CLI escreve em arquivo; nunca permitir sobrescrita.
            fd = os.open(saida, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            criados.append(saida)
            comando = ["supabase", "db", "dump", "--linked", "-f", str(saida), *flags]
            result = runner(comando, cwd=str(work), stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, check=False)
            if result.returncode != 0 or not saida.is_file() or saida.stat().st_size == 0:
                raise ValueError("falha_dump")
        return {"vinculo_conferido": True, "exportacao_executada": True,
                "arquivos_gerados": 3, "escopo": "sql_aplicacao_parcial",
                "backup_completo": False, "restauracao_comprovada": False}
    except Exception:
        for p in criados:
            p.unlink(missing_ok=True)
        raise


def main():
    p = argparse.ArgumentParser(description="HF198: exportar SQL parcial, sem Storage")
    p.add_argument("workspace")
    p.add_argument("destino")
    p.add_argument("--projeto", required=True, help="Referência de projeto esperada")
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    try:
        r = exportar_sql_hf198(args.workspace, args.destino,
                              projeto_esperado=args.projeto, executar=args.execute)
        success = True
    except (ValueError, OSError, UnicodeError):
        r = {"exportacao_executada": False, "backup_completo": False,
             "restauracao_comprovada": False, "erros": ["ambiente_ou_exportacao_invalida"]}
        success = False
    print(json.dumps(r, sort_keys=True))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
