"""HF245 — evidência local de versão e metadados, sem rede nem serviços.

A leitura do sistema de arquivos do processo não comprova publicação externa.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def conferir_release_local_hf245(raiz: str | Path) -> dict[str, object]:
    """Compara arquivos da versão instalada; não acessa banco nem rede."""
    root = Path(raiz)
    try:
        v_txt = (root / "VERSAO.txt").read_text(encoding="utf-8").strip()
        v = (root / "VERSAO").read_text(encoding="utf-8").strip()
        meta = json.loads((root / "RELEASE_INFO.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError, UnicodeError):
        return {"situacao": "Não verificável", "versao": "Não verificável",
                "detalhe": "Não foi possível conferir os arquivos de release locais.",
                "publicacao_externa_comprovada": False}
    if not isinstance(meta, dict):
        return {"situacao": "Não verificável", "versao": "Não verificável",
                "detalhe": "Metadados da release não verificáveis.",
                "publicacao_externa_comprovada": False}
    versao_meta = meta.get("version")
    versao = v_txt if v_txt and len(v_txt) <= 128 else "Não verificável"
    sha = str(meta.get("source_commit") or "")
    mesma_versao = bool(v_txt) and v_txt == v == versao_meta
    sha_valido = bool(re.fullmatch(r"[0-9a-fA-F]{40}", sha))
    if not mesma_versao or not sha_valido:
        return {"situacao": "Revisão necessária", "versao": versao,
                "detalhe": "Versão, metadados ou SHA de origem precisam de conferência.",
                "publicacao_externa_comprovada": False}
    return {"situacao": "Arquivos locais coerentes", "versao": versao,
            "detalhe": "A leitura confirma apenas os arquivos deste processo, não o deploy remoto, site ou banco.",
            "publicacao_externa_comprovada": False}
