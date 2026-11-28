"""HF87 — auditoria preventiva de segredos e ativacao segura de backups.

Examina somente arquivos rastreados no HEAD atual do Git. Nao acessa segredos,
nao busca valores no GitHub, nao altera configuracoes e nao verifica historico.
A saida lista apenas tipos de alerta e caminhos, nunca o conteudo encontrado.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from typing import Iterable


RULES = {
    "supabase_secret": re.compile(r"sb_secret_[a-zA-Z0-9_-]{20,}"),
    "github_classic_token": re.compile(r"gh[pousr]_[a-zA-Z0-9]{36,}"),
    "github_fine_grained_token": re.compile(r"github_pat_[a-zA-Z0-9_]{25,}"),
    "openai_secret": re.compile(r"sk-(?:proj-)?[a-zA-Z0-9_-]{35,}"),
    "telegram_bot_token": re.compile(r"(?<!\d)\d{8,12}:[a-zA-Z0-9_-]{35,}(?!\w)"),
    "pem_private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}
SCAN_SUFFIXES = frozenset({
    ".py", ".md", ".txt", ".json", ".toml", ".yaml", ".yml", ".ts", ".js",
    ".tsx", ".jsx", ".html", ".css", ".sql", ".sh", ".ini", ".cfg",
})
MAX_SCAN_BYTES = 12 * 1024 * 1024
BACKUP_WORKFLOW = ".github/workflows/hf86-backup-cifrado.yml"
EXPECTED_GUARD = (
    "github.event.repository.private == true",
    "github.ref == 'refs/heads/main'",
    "github.ref_protected == true",
)


def _bool_strict(value: str) -> bool:
    return str(value).strip().lower() == "true"


def arquivos_rastreados(root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
    )
    return sorted(p.decode("utf-8", errors="replace") for p in proc.stdout.split(b"\x00") if p)


def _sensitive_name(path: str) -> bool:
    p = PurePosixPath(path)
    name = p.name.lower()
    if name == "secrets.toml" or name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return True
    if name.endswith((".afbak", ".p12", ".pfx", ".pem", ".key")):
        return True
    if name.startswith("backup_") and name.endswith(".json"):
        return True
    if name in {"clientes_db.json", "historico_orcamentos.json", "usuarios_config.json"}:
        return True
    return False


def avaliar(root: Path, paths: Iterable[str], *, private: bool, main_protected: bool) -> dict:
    root = Path(root).resolve()
    findings = []
    checked = 0
    for name in paths:
        # Nunca ler fora da raiz do repositório, nem seguir symlinks arbitrarios.
        rel = PurePosixPath(name.replace("\\", "/"))
        if rel.is_absolute() or ".." in rel.parts:
            findings.append({"arquivo": name, "tipo": "caminho_invalido"})
            continue
        if _sensitive_name(name):
            findings.append({"arquivo": name, "tipo": "arquivo_sensivel_rastreado"})
            continue
        path = root.joinpath(*rel.parts)
        if not path.is_file() or path.is_symlink() or path.suffix.lower() not in SCAN_SUFFIXES:
            continue
        if path.stat().st_size > MAX_SCAN_BYTES:
            findings.append({"arquivo": name, "tipo": "arquivo_texto_maior_que_limite"})
            continue
        content = path.read_bytes().decode("utf-8", errors="replace")
        checked += 1
        for rule, pattern in RULES.items():
            if pattern.search(content):
                # NUNCA retornar trechos, valores, hash de token ou linhas.
                findings.append({"arquivo": name, "tipo": rule})
    workflow = (root / BACKUP_WORKFLOW)
    if not workflow.is_file():
        findings.append({"arquivo": BACKUP_WORKFLOW, "tipo": "workflow_backup_ausente"})
    else:
        text = workflow.read_text(encoding="utf-8")
        if not all(term in text for term in EXPECTED_GUARD):
            findings.append({"arquivo": BACKUP_WORKFLOW, "tipo": "bloqueio_backup_incompleto"})
        if "permissions:\n  contents: read" not in text:
            findings.append({"arquivo": BACKUP_WORKFLOW, "tipo": "permissao_backup_excessiva"})
        if "pull_request_target:" in text:
            findings.append({"arquivo": BACKUP_WORKFLOW, "tipo": "evento_privilegiado_inseguro"})
    return {
        "fonte": "arquivos_rastreados_HEAD",
        "historico_git_verificado": False,
        "arquivos_texto_verificados": checked,
        "segredos_ou_riscos_detectados": len(findings),
        "achados": findings,
        "backup_ativavel": private and main_protected and not findings,
        "repositorio_privado": private,
        "main_protegida": main_protected,
        "backup_bloqueado_com_seguranca": not (private and main_protected),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--repo-private", required=True)
    parser.add_argument("--main-protected", required=True)
    args = parser.parse_args()
    report = avaliar(
        args.root, arquivos_rastreados(args.root),
        private=_bool_strict(args.repo_private),
        main_protected=_bool_strict(args.main_protected),
    )
    # Nunca transmitir segredos (apenas nomes de arquivo e categorias).
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["achados"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
