"""HF214 — impede commitar arquivos com formato/caminho privado conhecido.

Somente NOMES de arquivos rastreados; nao abre arquivos, nem imprimi nomes
suspeitos, tokens, nomes de clientes ou caminhos. Bloqueia CI caso algum
arquivo privado passe a ser versionado, inclusive apos usar git add -f.
"""
from __future__ import annotations

import json
import posixpath
import re
import subprocess

PRIVATE_EXT = frozenset({
    ".pem", ".key", ".p12", ".pfx", ".age", ".sqlite",
    ".sqlite3", ".db", ".db-journal", ".db-wal", ".db-shm",
})
PRIVATE_DIR = frozenset({
    "privado", "comprovantes", "cifrados", "pacotes", "sql_backup",
    "storage_backup", "inventarios_privados", "evidencias_privadas",
    "backups", "uploads", "biblioteca_uploads",
})
PRIVATE_FILES = frozenset({
    ".env", "secrets.toml", "usuarios_config.json",
    "historico_orcamentos.json", "clientes_db.json",
    "estoque_db.json", "integracoes_db.json",
})


def _is_private(name):
    if not isinstance(name, str) or not name or "\x00" in name:
        return True
    if name.startswith("/") or "\\" in name:
        return True
    parts = name.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return True
    low = [p.lower() for p in parts]
    if any(p in PRIVATE_DIR for p in low[:-1]):
        return True
    base = low[-1]
    if base in PRIVATE_FILES or base.startswith(".env."):
        return True
    if any(base.endswith(s) for s in PRIVATE_EXT):
        return True
    return False


def auditar_nomes_rastreados(paths):
    if not isinstance(paths, (list, tuple)):
        raise ValueError("lista_invalida")
    if len(paths) > 50000:
        raise ValueError("muitos_arquivos")
    return {
        "arquivos_rastreados": len(paths),
        "arquivos_privados_detectados": sum(_is_private(p) for p in paths),
        "caminhos_ou_conteudos_publicados": False,
        "producao_consultada": False,
    }


def main():
    # git ls-files -z nao expande .gitignore: detecta arquivos ja versionados.
    p = subprocess.run(["git", "ls-files", "-z"], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, check=False, timeout=30)
    if p.returncode != 0:
        print(json.dumps({"gate_aprovado": False,
                          "erro": "git_indisponivel"}))
        return 1
    files = [s.decode("utf-8", errors="replace")
             for s in p.stdout.split(b"\x00") if s]
    result = auditar_nomes_rastreados(files)
    result["gate_aprovado"] = result["arquivos_privados_detectados"] == 0
    print(json.dumps(result, sort_keys=True))
    return 0 if result["gate_aprovado"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
