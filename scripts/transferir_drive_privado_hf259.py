"""HF259: private, append-only transfer of authenticated encrypted backup bundles.

Reads only local .age files, manifesto.json and manifesto.hmac. Requires a
local rclone OAuth configuration. Never exports database or obtains Google
credentials itself. No upload unless --execute is explicit.
"""
from __future__ import annotations

import argparse
import configparser
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess

from autenticar_manifesto_backup_hf191 import (
    _chave_externa, verificar_backup_autenticado_hf191,
)

_REMOTE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,39}:$")
_SNAPSHOT = re.compile(r"^AF-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}$")


def _inside_git(path: Path) -> bool:
    resolved = path.resolve()
    return any((ancestor / ".git").exists() or (ancestor / ".git").is_symlink()
               for ancestor in (resolved, *resolved.parents))


def _private(path: Path, *, directory: bool) -> bool:
    if os.name != "posix":
        return False  # Use a private Linux/WSL executor; Windows ACL is different.
    try:
        entry = path.lstat()
    except OSError:
        return False
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    return kind(entry.st_mode) and entry.st_uid == os.getuid() and not (entry.st_mode & 0o077)



def _validar_destino_drive_privado(config: Path, remote: str, *, expected_folder: str) -> None:
    """Fail closed if rclone remote does not target the approved Drive folder.

    Only configuration metadata is examined, never credentials or token values.
    Authorization of the Google account still needs an interactive local check.
    """
    if not isinstance(expected_folder, str) or not re.fullmatch(r"[A-Za-z0-9_-]{15,128}", expected_folder):
        raise ValueError("id_da_pasta_esperada_invalido")
    name = remote[:-1]
    # Environment overrides can silently change rclone's remote configuration.
    prefix = "RCLONE_CONFIG_" + name.upper().replace("-", "_") + "_"
    if any(key.startswith(prefix) for key in os.environ):
        raise ValueError("substituicao_ambiental_do_remote_bloqueada")
    parser = configparser.ConfigParser(interpolation=None)
    try:
        if not parser.read(config, encoding="utf-8") or name not in parser:
            raise ValueError("remote_nao_configurado")
        section = parser[name]
        if section.get("type", "").strip().lower() != "drive":
            raise ValueError("remote_nao_e_google_drive")
        if section.get("root_folder_id", "").strip() != expected_folder:
            raise ValueError("pasta_google_drive_nao_corresponde")
        if not section.get("client_id", "").strip():
            raise ValueError("cliente_oauth_proprio_nao_configurado")
    except (configparser.Error, OSError, UnicodeError) as exc:
        raise ValueError("configuracao_rclone_invalida") from exc


def preparar_envio_hf259(
    pacote: str | Path, remote: str, snapshot: str,
    *, buckets: int, objetos: int, app_rows: int,
    executar: bool = False, runner=None,
) -> dict:
    """Fail closed; returns no paths, tokens or client data.

    All entries are already encrypted and authenticated by previous HF modules.
    'check --download' hashes full content via remote retrieval after copy.
    """
    source = Path(pacote)
    if not _REMOTE.fullmatch(remote) or not _SNAPSHOT.fullmatch(snapshot):
        raise ValueError("destino_ou_snapshot_invalido")
    if any(type(x) is not int or x < 0 for x in (buckets, objetos, app_rows)):
        raise ValueError("contagens_esperadas_invalidas")
    if not _private(source, directory=True) or _inside_git(source):
        raise ValueError("pasta_do_pacote_insegura")
    assinatura = source / "manifesto.hmac"
    if not _private(source / "manifesto.json", directory=False) or not _private(assinatura, directory=False):
        raise ValueError("manifesto_ou_assinatura_inseguros")
    key = _chave_externa()  # Never write or print this key.
    verificacao = verificar_backup_autenticado_hf191(
        source, key, buckets=buckets, objetos=objetos, app_rows=app_rows,
    )
    if not verificacao.get("integridade_local_autenticada"):
        raise ValueError("integridade_ou_autenticacao_reprovadas")
    # HF190 checks no extra entries, all expected .age names and their SHA256.
    bundle = json.loads((source / "manifesto.json").read_text(encoding="utf-8"))
    for record in bundle["arquivos"]:
        path = source / record["arquivo"]
        if not _private(path, directory=False) or _inside_git(path):
            raise ValueError("arquivo_cifrado_inseguro")
    nomes_aprovados = sorted(["manifesto.json", "manifesto.hmac"] + [entry["arquivo"] for entry in bundle["arquivos"]])
    result = {
        "preflight_aprovado": True,
        "envio_executado": False,
        "integridade_remota_comprovada": False,
        "restauracao_comprovada": False,
        "arquivos_cifrados": len(bundle["arquivos"]),
        "snapshot": snapshot,
    }
    if not executar:
        return result
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        raise ValueError("execucao_em_ci_bloqueada")
    config_path = os.environ.get("RCLONE_CONFIG", "")
    if not config_path:
        raise ValueError("configuracao_rclone_explicita_obrigatoria")
    config = Path(config_path)
    if not _private(config, directory=False) or _inside_git(config):
        raise ValueError("credencial_rclone_insegura")
    if config.resolve() == source.resolve() or source.resolve() in config.resolve().parents:
        raise ValueError("credencial_rclone_dentro_do_pacote")
    _validar_destino_drive_privado(
        config, remote,
        expected_folder=os.environ.get("ALPHAFEST_BACKUP_DRIVE_FOLDER_ID", ""),
    )
    if shutil.which("rclone") is None and runner is None:
        raise ValueError("rclone_indisponivel")
    runner = subprocess.run if runner is None else runner
    # HF259: fail closed if destination already exists. Never re-use an old
    # snapshot, even when its bytes happen to match the current local bundle.
    root_listing = runner(
        ["rclone", "lsf", remote, "--dirs-only", "--max-depth", "1"],
        capture_output=True, text=True, check=False,
    )
    if root_listing.returncode != 0:
        raise ValueError("destino_remoto_nao_verificavel")
    existing = {line.strip().rstrip("/") for line in (root_listing.stdout or "").splitlines()}
    if snapshot in existing:
        raise ValueError("snapshot_remoto_ja_existente")
    destination = remote + snapshot
    # No 'sync', 'move', 'delete' or purge: preserve remote snapshots.
    # Only manifest-approved paths may be transferred, even if a new file
    # appears in the source folder after preflight. List is passed via stdin.
    allowlist = "\n".join(nomes_aprovados) + "\n"
    copy_command = ["rclone", "copy", str(source), destination,
                    "--immutable", "--files-from", "-", "--transfers", "1", "--checkers", "2"]
    copied = runner(copy_command, input=allowlist,
                    capture_output=True, text=True, check=False)
    if copied.returncode != 0:
        raise ValueError("falha_no_envio_ou_na_verificacao_remota")
    # Detect an altered source even if a change happened during upload.
    repeat = verificar_backup_autenticado_hf191(
        source, key, buckets=buckets, objetos=objetos, app_rows=app_rows,
    )
    if not repeat.get("integridade_local_autenticada"):
        raise ValueError("pacote_alterado_durante_envio")
    # Unfiltered check detects any extra files on the remote, too.
    checked = runner(["rclone", "check", str(source), destination,
                      "--download", "--checkers", "2"],
                     capture_output=True, text=True, check=False)
    if checked.returncode != 0:
        # Do not delete a partially transferred snapshot automatically.
        raise ValueError("falha_no_envio_ou_na_verificacao_remota")
    result["envio_executado"] = True
    result["integridade_remota_comprovada"] = True
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="HF259: transport only encrypted, authenticated backups")
    parser.add_argument("pacote", help="Private local folder containing only encrypted snapshot")
    parser.add_argument("--remote", required=True, help="Named rclone remote root, e.g. alphafestdrive:")
    parser.add_argument("--snapshot", required=True, help="Unique AF-YYYYMMDDThhmmssZ-xxxxxxxx snapshot ID")
    parser.add_argument("--buckets", required=True, type=int)
    parser.add_argument("--objetos", required=True, type=int)
    parser.add_argument("--app-rows", required=True, type=int)
    parser.add_argument("--execute", action="store_true", help="Allow real copy and download check")
    args = parser.parse_args()
    try:
        result = preparar_envio_hf259(
            args.pacote, args.remote, args.snapshot,
            buckets=args.buckets, objetos=args.objetos, app_rows=args.app_rows,
            executar=args.execute,
        )
        status = 0
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError):
        result = {
            "preflight_aprovado": False, "envio_executado": False,
            "integridade_remota_comprovada": False, "restauracao_comprovada": False,
            "erro": "preflight_ou_transferencia_reprovada",
        }
        status = 1
    print(json.dumps(result, sort_keys=True))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
