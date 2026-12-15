"""Ícones próprios com aparência 3D para cards do Criaê.

SVGs leves, decorativos e responsivos: sem dependência de CDN, sem fontes
especiais e sem recriar logotipo ou mascotes oficiais da AlphaFest.
"""
from __future__ import annotations
import re

from html import escape

# A geometria fica separada da apresentação para permitir usar o mesmo
# ícone nos cards sem inflar a carga da página com imagens grandes.
_ICONS = {
    "livre": """
      <path d="M28 24 39 18l9 6 9-6 11 6 14 20-13 10-6-9v30H33V45l-6 9-13-10Z" fill="url(#silver)" stroke="#4686ba" stroke-width="2.3" stroke-linejoin="round"/>
      <path d="M38 19q10 18 20 0" fill="#d2e9fa" stroke="#8fb6d7" stroke-width="2"/>
      <path d="M33 70h30M19 43l8 7m42 0 8-7" stroke="#81b4d8" stroke-width="2.5" stroke-linecap="round"/>
      <path d="M35 31q13 6 27 0" stroke="#fff" stroke-width="2" fill="none" opacity=".85"/>
    """,
    "contorno": """
      <path d="M28 24 39 18l9 6 9-6 11 6 14 20-13 10-6-9v30H33V45l-6 9-13-10Z" fill="url(#silver)" stroke="#4686ba" stroke-width="2.3" stroke-linejoin="round"/>
      <path d="M38 19q10 18 20 0" fill="#d2e9fa" stroke="#8fb6d7" stroke-width="2"/>
      <path d="m41 44-1-9 7 5q5-2 10 0l7-5-1 9c5 5 4 11-1 15q-13 9-26 0c-5-4-6-10-1-15Z" fill="none" stroke="#1763a4" stroke-width="2.8" stroke-linejoin="round"/>
      <path d="M44 49h.1m15 0h.1" stroke="#1763a4" stroke-width="3.2" stroke-linecap="round"/>
      <path d="m49 54 3 2 3-2" stroke="#1763a4" stroke-width="2.1" fill="none" stroke-linecap="round"/>
    """,
    "cenario": """
      <path d="M28 24 39 18l9 6 9-6 11 6 14 20-13 10-6-9v30H33V45l-6 9-13-10Z" fill="url(#silver)" stroke="#4686ba" stroke-width="2.3" stroke-linejoin="round"/>
      <path d="M38 19q10 18 20 0" fill="#d2e9fa" stroke="#8fb6d7" stroke-width="2"/>
      <path d="M36 66q16 8 28 0" fill="none" stroke="#3ba96c" stroke-width="4" stroke-linecap="round"/>
      <path d="M40 54 51 44l11 10v13H40Z" fill="url(#yellow)" stroke="#dd9d00" stroke-width="1.5"/>
      <path d="m38 55 13-12 13 12" fill="none" stroke="#ee4aa0" stroke-width="5" stroke-linejoin="round"/>
      <rect x="47" y="57" width="7" height="10" rx="2" fill="#347cb9"/>
      <path d="M68 61V45" stroke="#94644a" stroke-width="3"/>
      <circle cx="68" cy="46" r="7" fill="url(#green)"/>
      <circle cx="35" cy="41" r="3" fill="url(#yellow)"/>
    """,
    "escolha": """
      <path d="m24 34 7-4 6 4 6-4 7 4 8 13-8 6-3-5v22H27V48l-3 5-8-6Z" fill="url(#silver)" stroke="#4686ba" stroke-width="2.1" stroke-linejoin="round"/>
      <path d="M31 30q6 11 12 0" fill="none" stroke="#83afd1" stroke-width="2"/>
      <path d="M53 46h27v30H53Z" fill="url(#yellow)" stroke="#c59125" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M60 46v-7q0-9 7-9t7 9v7" fill="none" stroke="#d7a43e" stroke-width="4" stroke-linecap="round"/>
      <path d="M59 70h15" stroke="#ffeaa4" stroke-width="3" opacity=".7"/>
      <circle cx="70" cy="58" r="4" fill="url(#pink)"/>
    """,
    "monte": """
      <path d="M16 34q0-5 5-5h22q5 0 5 5v21q0 5-5 5H21q-5 0-5-5Z" fill="url(#silver)" stroke="#77a4c4" stroke-width="2.2"/>
      <path d="M27 36 24 32l-4 6v6q-4 5 0 10c5 5 13 5 18 0 4-5 4-9 0-13v-9l-5 5Z" fill="url(#yellow)" stroke="#c49327" stroke-width="1.5"/>
      <circle cx="26" cy="46" r="2" fill="#3b5274"/><circle cx="34" cy="46" r="2" fill="#3b5274"/>
      <path d="m27 51 3 2 3-2" stroke="#3b5274" stroke-width="2" fill="none" stroke-linecap="round"/>
      <g transform="translate(44 24) rotate(8 18 20)">
        <path d="M18 3 23 15l13 1-10 9 3 13-11-7-11 7 3-13L0 16l13-1Z" fill="url(#yellow)" stroke="#d59b1c" stroke-width="2"/>
      </g>
      <path d="M65 65q-15 5-17-10c5-3 10-3 13 2q8-11 17-5 6 9-3 14c-4 3-7 2-10-1Z" fill="url(#pink)" stroke="#d83e93" stroke-width="2"/>
      <circle cx="64" cy="60" r="4" fill="url(#yellow)"/>
    """,
    "personalize": """
      <path d="M21 60h57v16H21Z" fill="url(#blue)" stroke="#115387" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M28 55h43v11H28Z" fill="url(#silver)" stroke="#8aa7c4" stroke-width="2"/>
      <path d="m28 51 10-25h36l-10 25Z" fill="url(#blue)" stroke="#12588d" stroke-width="2" stroke-linejoin="round"/>
      <path d="m36 29 3-9h36" fill="none" stroke="#145891" stroke-width="6" stroke-linecap="round"/>
      <path d="M38 48h27" stroke="#f8b64f" stroke-width="4" stroke-linecap="round"/>
      <path d="M25 71h50" stroke="#7ed4f8" stroke-width="2.3" stroke-linecap="round"/>
      <path d="M25 76v5m49-5v5" stroke="#0e4778" stroke-width="5" stroke-linecap="round"/>
    """,
    "leve": """
      <path d="M24 38h49l-5 43H29Z" fill="url(#blue)" stroke="#14598f" stroke-width="2.3" stroke-linejoin="round"/>
      <path d="M35 40V31q0-13 13-13t13 13v9" fill="none" stroke="#eacb8e" stroke-width="5" stroke-linecap="round"/>
      <path d="M28 41h41l-2 6H30Z" fill="#69c5e8" opacity=".75"/>
      <path d="M37 54q11-12 22 0l-6 17H43Z" fill="#f5faff" stroke="#bad5e9" stroke-width="2" stroke-linejoin="round"/>
      <path d="m42 54 6 6 6-6" fill="none" stroke="#9fbfdd" stroke-width="2"/>
      <path d="M48 62l3 2-3 3-3-3Z" fill="url(#pink)"/>
      <path d="M70 33q5-10 10-5 7 6 0 12-5 3-10-7Z" fill="url(#yellow)" stroke="#d6a13b" stroke-width="1.4"/>
      <path d="M70 33q-8-10-13-5-7 6 0 12 5 3 13-7Z" fill="url(#yellow)" stroke="#d6a13b" stroke-width="1.4"/>
    """,

    "bone": """
      <path d="M18 61Q17 34 43 27q23-5 35 22l-5 12Z" fill="url(#blue)" stroke="#1464a4" stroke-width="2.5"/>
      <path d="M37 33q12-7 25 4" fill="none" stroke="#d4f4ff" stroke-width="3" stroke-linecap="round"/>
      <path d="M17 60Q51 52 88 63q-16 17-63 10Z" fill="url(#silver)" stroke="#498fbe" stroke-width="2.6"/>
      <circle cx="50" cy="42" r="7" fill="url(#yellow)"/>
    """,
    "necessaire": """
      <rect x="17" y="36" width="63" height="42" rx="9" fill="url(#silver)" stroke="#508fbf" stroke-width="2.5"/>
      <path d="M18 44h61" stroke="#2376b4" stroke-width="4"/><path d="M52 40v12" stroke="#edaf3e" stroke-width="5" stroke-linecap="round"/>
      <path d="M45 54l4 7 8 1-6 6 2 8-8-4-8 4 2-8-6-6 8-1Z" fill="url(#pink)" stroke="#cc448f" stroke-width="1.8"/>
    """,
    "caneca-porcelana": """
      <path d="M22 30h49v48q-2 9-24 9T22 78Z" fill="url(#silver)" stroke="#498eba" stroke-width="2.6"/>
      <path d="M69 41q22-3 22 14 0 18-22 14" fill="none" stroke="#498eba" stroke-width="8"/>
      <path d="M69 42q17-2 17 13 0 13-17 11" fill="none" stroke="#e8f8ff" stroke-width="3"/>
      <path d="M42 47 46 57l11 1-8 7 3 11-10-6-10 6 3-11-8-7 11-1Z" fill="url(#blue)" stroke="#237db3" stroke-width="1.5"/>
      <path d="M23 35h46" stroke="#fff" stroke-width="4" opacity=".8"/>
    """,
    "caneca-polimero": """
      <path d="M23 28h45v50q-2 9-23 9T23 78Z" fill="url(#blue)" stroke="#126b9d" stroke-width="2.5"/>
      <path d="M67 40q20-2 20 15 0 16-20 13" fill="none" stroke="#2676aa" stroke-width="8"/>
      <path d="M67 42q16-2 16 13 0 12-16 10" fill="none" stroke="#a5e6ff" stroke-width="3"/>
      <path d="M43 48q11-9 18 1 7 11-18 25-25-14-18-25 8-10 18-1Z" fill="url(#pink)" stroke="#d43e91" stroke-width="2"/>
      <path d="M25 33h40" stroke="#dff8ff" stroke-width="3" opacity=".7"/>
    """,
    "chaveiro": """
      <circle cx="48" cy="20" r="10" fill="none" stroke="#9dbacf" stroke-width="5"/>
      <path d="M48 30v7" stroke="#8daec5" stroke-width="4"/>
      <rect x="20" y="40" width="56" height="41" rx="10" fill="url(#blue)" stroke="#1267a2" stroke-width="2.8"/>
      <rect x="26" y="46" width="16" height="28" rx="5" fill="url(#yellow)" stroke="#d29b2e"/>
      <rect x="44" y="46" width="25" height="28" rx="5" fill="url(#pink)" stroke="#c7448e"/>
      <path d="M32 52v16m-4-8h9M52 67V53h9M52 60h8" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
    """,
    "blocos-3d": """
      <path d="M22 31 37 22l18 8-16 10Z" fill="url(#yellow)" stroke="#ca9130" stroke-width="2"/>
      <path d="M22 31v24l17 10V40Z" fill="url(#blue)" stroke="#1e75af" stroke-width="2"/>
      <path d="M39 40v25l16-11V30Z" fill="url(#pink)" stroke="#c84a93" stroke-width="2"/>
      <path d="M49 53 64 44l18 8-17 10Z" fill="url(#yellow)" stroke="#ca9130" stroke-width="2"/>
      <path d="M49 53v23l16 9V62Z" fill="url(#blue)" stroke="#1e75af" stroke-width="2"/>
      <path d="M65 62v23l17-11V52Z" fill="url(#pink)" stroke="#c84a93" stroke-width="2"/>
      <path d="M30 43v10m-3-5h7M59 65v12m-3-6h6" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
    """,
    "cordao": """
      <path d="M34 27q-17 4-16 25 0 21 28 24 25 3 27-17 2-18-14-23" fill="none" stroke="url(#blue)" stroke-width="9" stroke-linecap="round"/>
      <path d="M58 36q17-4 21 13" stroke="url(#pink)" stroke-width="7" fill="none" stroke-linecap="round"/>
      <circle cx="52" cy="29" r="12" fill="none" stroke="#97b3c9" stroke-width="5"/>
      <path d="M51 41v8" stroke="#97b3c9" stroke-width="4"/>
      <rect x="42" y="48" width="23" height="28" rx="6" fill="url(#yellow)" stroke="#d09a28" stroke-width="2"/>
      <path d="M47 55h13l-10 12h10" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
    """,
}


def icone_3d(chave: str, *, tamanho: int = 72, instancia: str = "") -> str:
    """SVG decorativo com IDs únicos quando a mesma figura é reutilizada."""
    if chave not in _ICONS:
        raise KeyError(f"Ícone Criaê desconhecido: {chave}")
    if instancia and not re.fullmatch(r"[a-z0-9-]{1,40}", instancia):
        raise ValueError("Identificador de instância de ícone inválido")
    tamanho = min(96, max(40, int(tamanho)))
    ident = "ac3d-" + chave + ("-" + instancia if instancia else "")
    shapes = _ICONS[chave].replace("url(#", f"url(#{ident}-")
    return f'''<svg class="ac-3d-icon" width="{tamanho}" height="{tamanho}"
      viewBox="0 0 96 96" xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="{ident}-silver" x1="0" y1="0" x2=".8" y2="1">
          <stop offset="0" stop-color="#ffffff"/>
          <stop offset=".52" stop-color="#f3f8fd"/>
          <stop offset="1" stop-color="#c5deee"/>
        </linearGradient>
        <linearGradient id="{ident}-blue" x1=".05" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#9ce9ff"/>
          <stop offset=".39" stop-color="#27a5e1"/>
          <stop offset="1" stop-color="#095293"/>
        </linearGradient>
        <linearGradient id="{ident}-pink" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#ffbbe4"/>
          <stop offset=".4" stop-color="#ff53ad"/>
          <stop offset="1" stop-color="#d51b80"/>
        </linearGradient>
        <linearGradient id="{ident}-yellow" x1=".1" y1="0" x2=".9" y2="1">
          <stop offset="0" stop-color="#fff5bc"/>
          <stop offset=".42" stop-color="#ffce4a"/>
          <stop offset="1" stop-color="#e59b22"/>
        </linearGradient>
        <linearGradient id="{ident}-green" x1="0" y1="0" x2=".7" y2="1">
          <stop offset="0" stop-color="#d6fa94"/>
          <stop offset=".55" stop-color="#72d767"/>
          <stop offset="1" stop-color="#2caa73"/>
        </linearGradient>
        <filter id="{ident}-shadow" x="-35%" y="-35%" width="180%" height="185%">
          <feDropShadow dx="0" dy="3" stdDeviation="2" flood-color="#104b78" flood-opacity=".18"/>
        </filter>
      </defs>
      <g filter="url(#{ident}-shadow)">{shapes}</g>
    </svg>'''
