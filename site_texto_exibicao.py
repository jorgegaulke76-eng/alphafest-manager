"""Normalização de textos para exibição pública do site AlphaFest.

Os nomes de produtos, categorias e subcategorias vêm do Catálogo/Galeria do
Manager e frequentemente estão em CAIXA ALTA ou com grafia incorreta. Este
módulo corrige apenas a *exibição*: slugs, URLs, busca e mensagens de
WhatsApp continuam usando o texto original, para não quebrar links nem
referências existentes.
"""
from __future__ import annotations

import re
from typing import Any

# Correções de grafia conhecidas (chave sem acento/caixa -> forma correta).
CORRECOES_GRAFIA = {
    "desconstruido": "desconstruído",
    "ligthyear": "Lightyear",
    "lightyear": "Lightyear",
    "neom": "néon",
    "personalisado": "personalizado",
    "personalisada": "personalizada",
    "personalisados": "personalizados",
    "personalisadas": "personalizadas",
    "acrilico": "acrílico",
    "acrilica": "acrílica",
    "acrilicos": "acrílicos",
    "acrilicas": "acrílicas",
    "termico": "térmico",
    "termica": "térmica",
    "termicos": "térmicos",
    "termicas": "térmicas",
    "magico": "mágico",
    "magica": "mágica",
    "unicornio": "unicórnio",
    "aniversario": "aniversário",
    "chapeu": "chapéu",
    "balao": "balão",
    "baloes": "balões",
    "convite": "convite",
    "papelaria": "papelaria",
    "gravacao": "gravação",
    "impressao": "impressão",
    "decoracao": "decoração",
    "personalizacao": "personalização",
}

# Palavras que ficam minúsculas no meio do título (pt-BR).
_MENORES = {
    "a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em",
    "para", "com", "sem", "por", "ao", "aos", "à", "às", "no", "na",
    "nos", "nas", "um", "uma",
}

# Siglas/unidades que mantêm a forma própria.
_PRESERVAR = {
    "3d": "3D", "uv": "UV", "dtf": "DTF", "led": "LED", "pvc": "PVC",
    "mdf": "MDF", "eva": "EVA", "a4": "A4", "a3": "A3", "cm": "cm",
    "mm": "mm", "ml": "ml", "kg": "kg", "g": "g", "un": "un",
    "alphafest": "AlphaFest",
}


def _texto(valor: Any) -> str:
    return re.sub(r"\s+", " ", str(valor or "")).strip()


def _maioria_caixa_alta(texto: str) -> bool:
    letras = [c for c in texto if c.isalpha()]
    if len(letras) < 4:
        return False
    maiusculas = sum(1 for c in letras if c.isupper())
    return maiusculas / len(letras) >= 0.7


def _corrigir_palavra(palavra: str) -> str:
    """Aplica correção de grafia preservando pontuação ao redor."""
    m = re.match(r"^([^\wÀ-ÿ]*)([\wÀ-ÿ-]+)([^\wÀ-ÿ]*)$", palavra, re.UNICODE)
    if not m:
        return palavra
    antes, nucleo, depois = m.groups()
    chave = nucleo.casefold()
    if chave in CORRECOES_GRAFIA:
        corrigida = CORRECOES_GRAFIA[chave]
        if nucleo[:1].isupper() and corrigida[:1].islower():
            corrigida = corrigida[:1].upper() + corrigida[1:]
        return f"{antes}{corrigida}{depois}"
    return palavra


def nome_exibicao(valor: Any) -> str:
    """Retorna o nome pronto para exibição, sem alterar o dado de origem.

    - Corrige grafias conhecidas em qualquer caixa.
    - Se o texto está majoritariamente em CAIXA ALTA, normaliza a
      capitalização (primeira letra maiúscula, conectivos minúsculos,
      siglas/unidades preservadas).
    - Textos já escritos normalmente são mantidos como estão.
    """
    texto = _texto(valor)
    if not texto:
        return texto
    palavras = [_corrigir_palavra(p) for p in texto.split(" ")]
    if not _maioria_caixa_alta(texto):
        return " ".join(palavras)
    saida = []
    for indice, palavra in enumerate(palavras):
        m = re.match(r"^([^\wÀ-ÿ]*)([\wÀ-ÿ-]+)([^\wÀ-ÿ]*)$", palavra, re.UNICODE)
        if not m:
            saida.append(palavra)
            continue
        antes, nucleo, depois = m.groups()
        chave = nucleo.casefold()
        if chave in _PRESERVAR:
            nucleo = _PRESERVAR[chave]
        elif indice > 0 and chave in _MENORES:
            nucleo = chave
        elif any(c.isdigit() for c in nucleo) and not nucleo.isalpha():
            nucleo = nucleo.lower()
            # 350ML -> 350ml; 24" permanece; 3D já tratado em _PRESERVAR.
            nucleo = re.sub(r"(?<=\d)(ml|cm|mm|kg|g|un)$", lambda mm: mm.group(1), nucleo)
        else:
            nucleo = nucleo[:1].upper() + nucleo[1:].lower()
        saida.append(f"{antes}{nucleo}{depois}")
    return " ".join(saida)
