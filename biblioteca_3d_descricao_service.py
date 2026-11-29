"""Sugestao local, deterministica e editavel para descricao curta de modelos 3D."""
from pathlib import Path
import re


def nome_do_modelo(nome: str) -> str:
    base = Path(str(nome or "").strip()).stem
    base = re.sub(r"[_-]+", " ", base)
    base = re.sub(r"\\s+", " ", base).strip()
    return base[:110]


def sugerir_descricao_curta(nome: str) -> str:
    titulo = nome_do_modelo(nome)
    if not titulo:
        return ""
    # Nao presumir dimensoes, material, licenca ou detalhes visuais.
    nome_lower = titulo.casefold()
    if "chaveiro" in nome_lower:
        return f"{titulo}: modelo para chaveiro personalizado em impressao 3D. Consulte as opcoes de producao."
    if any(term in nome_lower for term in ("suporte", "organizador", "porta ")):
        return f"{titulo}: modelo para producao em impressao 3D. Consulte medidas, cores e acabamento."
    return f"{titulo}: modelo para impressao 3D personalizada. Consulte opcoes de material, cores e acabamento."
