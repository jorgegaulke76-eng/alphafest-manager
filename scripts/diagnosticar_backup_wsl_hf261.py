"""HF261: non-invasive local readiness report for AlphaFest private backups.

NO downloads, installs, network, Drive access, secret output or data operations.
Reports only fixed status codes, never local paths or configuration contents.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys

from transferir_drive_privado_hf259 import (
    _inside_git, _private, _validar_destino_drive_privado,
)

_GOOD = "ok"
_PENDING = "pendente"
_BLOCKED = "bloqueado"
_UNVERIFIED = "nao_verificado"


def diagnosticar_hf261(*, which=shutil.which, platform_name=None) -> dict:
    system = sys.platform if platform_name is None else platform_name
    result = {
        "hf": "HF261",
        "modo": "somente_leitura",
        "alteracoes_executadas": False,
        "dados_reais_acessados": False,
        "conexao_drive_realizada": False,
        "conta_google_autenticada": _UNVERIFIED,
        "restauracao_comprovada": False,
        "checks": {},
    }
    checks = result["checks"]
    checks["ambiente_linux_wsl"] = _GOOD if system.startswith("linux") and os.name == "posix" else _BLOCKED
    checks["python_compativel"] = _GOOD if sys.version_info >= (3, 11) else _PENDING

    for binary, key in (("age", "age_instalado"), ("rclone", "rclone_instalado")):
        checks[key] = _GOOD if which(binary) else _PENDING

    cfg = os.environ.get("RCLONE_CONFIG", "")
    folder = os.environ.get("ALPHAFEST_BACKUP_DRIVE_FOLDER_ID", "")
    checks["configuracao_rclone_privada"] = _PENDING
    checks["pasta_drive_validada_em_arquivo_local"] = _PENDING
    if cfg and checks["ambiente_linux_wsl"] == _GOOD:
        path = Path(cfg)
        # Conservative fail-closed on common WSL mounts of Windows filesystems.
        resolved = path.resolve()
        if str(resolved).startswith("/mnt/") or not _private(path, directory=False) or _inside_git(path):
            checks["configuracao_rclone_privada"] = _BLOCKED
        else:
            checks["configuracao_rclone_privada"] = _GOOD
            if folder:
                try:
                    _validar_destino_drive_privado(
                        path, "alphafestdrive:", expected_folder=folder,
                    )
                except ValueError:
                    checks["pasta_drive_validada_em_arquivo_local"] = _BLOCKED
                else:
                    checks["pasta_drive_validada_em_arquivo_local"] = _GOOD
    # A correct local config cannot prove which Google user actually granted OAuth.
    checks["usuario_google_verificado_no_navegador"] = _UNVERIFIED
    checks["chave_age_permanente_guardada_offline"] = _UNVERIFIED
    checks["restauracao_completa_testada"] = _UNVERIFIED
    required = [
        "ambiente_linux_wsl", "python_compativel", "age_instalado",
        "rclone_instalado", "configuracao_rclone_privada",
        "pasta_drive_validada_em_arquivo_local",
    ]
    result["preflight_local_ok"] = all(checks[k] == _GOOD for k in required)
    result["status"] = (
        _BLOCKED if any(checks[k] == _BLOCKED for k in required)
        else _GOOD if result["preflight_local_ok"] else _PENDING
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="HF261: offline Windows/WSL backup readiness check")
    parser.add_argument("--json", action="store_true", help="Print a safe JSON report (default)")
    parser.parse_args()
    report = diagnosticar_hf261()
    print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
    return 0 if report["preflight_local_ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
