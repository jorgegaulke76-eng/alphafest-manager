"""HF155 — verifica uma cópia LOCAL já existente, sem criar ou enviar backups.

Não usa Supabase, credenciais, rede ou banco. Não imprime nomes de arquivos.
A verificação de SHA-256 prova apenas correspondência com o manifesto, não
restaurabilidade, completude de schemas nem segurança do destino.
"""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path, PurePosixPath

SHA = re.compile(r"^[0-9a-f]{64}$")


def verificar_conjunto_hf155(pasta: str | Path, manifesto: dict) -> dict:
    """Falha fechado em itens ilegíveis, symlinks e manifesto incompleto."""
    resultado = {"valido": False, "banco_verificado": False,
                 "storage_verificado": False, "itens_verificados": 0,
                 "restauracao_comprovada": False}
    base = Path(pasta)
    if not isinstance(manifesto, dict) or manifesto.get("versao") != 1:
        return resultado
    itens = manifesto.get("arquivos")
    if not isinstance(itens, list) or not itens or len(itens) > 100000:
        return resultado
    if not base.is_dir() or base.is_symlink():
        return resultado
    tipos = set()
    nomes = set()
    for item in itens:
        if not isinstance(item, dict):
            return resultado
        nome = item.get("caminho")
        tipo = item.get("tipo")
        hash_esperado = item.get("sha256")
        if not isinstance(nome, str) or not isinstance(hash_esperado, str):
            return resultado
        if tipo not in ("postgresql", "storage") or not SHA.fullmatch(hash_esperado):
            return resultado
        if "\\" in nome or not nome or nome in nomes:
            return resultado
        rel = PurePosixPath(nome)
        if rel.is_absolute() or any(p in ("..", ".", "") for p in nome.split("/")):
            return resultado
        nomes.add(nome)
        arquivo = base.joinpath(*rel.parts)
        # Também proíbe links simbólicos em qualquer componente do caminho.
        if any(p.is_symlink() for p in (arquivo, *arquivo.parents) if p != base.parent):
            return resultado
        if not arquivo.is_file():
            return resultado
        try:
            h = hashlib.sha256()
            with arquivo.open("rb") as f:
                for bloco in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(bloco)
            if h.hexdigest() != hash_esperado:
                return resultado
        except OSError:
            return resultado
        tipos.add(tipo)
        resultado["itens_verificados"] += 1
    resultado["banco_verificado"] = "postgresql" in tipos
    resultado["storage_verificado"] = "storage" in tipos
    resultado["valido"] = resultado["banco_verificado"] and resultado["storage_verificado"]
    return resultado


def verificar_manifesto_json_hf155(pasta: str | Path, manifesto_path: str | Path) -> dict:
    try:
        documento = json.loads(Path(manifesto_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        documento = None
    return verificar_conjunto_hf155(pasta, documento)
