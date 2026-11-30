"""HF111: selo comercial AlphaFest em COPIAS de visualizacao de modelos 3D.

Nao altera bytes do 3MF/STL nem a foto de origem. Creditos/licencas do
criador continuam sujeitos as respectivas condicoes e nao sao transferidos.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path


_LOGO = Path(__file__).resolve().parent / "assets" / "mascotes" / "logo_wordmark_transparent.png"


def origem_automatica_3d(nome_imagem: str) -> bool:
    """Aplica somente a imagens geradas pelo fluxo de miniaturas."""
    nome = Path(str(nome_imagem or "")).name.casefold()
    return "_previa" in nome and nome.endswith((".png", ".jpg", ".jpeg", ".webp"))


def aplicar_selo_alphafest(dados: bytes, *, logo_path: str | Path | None = None) -> bytes:
    """Retorna PNG de apresentacao. Requer logo oficial; falha sem modificar origem."""
    from PIL import Image, ImageOps
    caminho = Path(logo_path) if logo_path is not None else _LOGO
    with Image.open(BytesIO(dados)) as original, Image.open(caminho) as marca:
        original.load()
        if original.width < 80 or original.height < 80:
            raise ValueError("Imagem muito pequena para selo.")
        if original.width * original.height > 16_000_000:
            raise ValueError("Imagem muito grande para selo.")
        base = original.convert("RGBA")
        logo = marca.convert("RGBA")
        if not logo.getbbox():
            raise ValueError("Logo sem conteudo.")
        # Selo discreto, usando a marca real e sem reconstruir suas letras.
        limite_w = max(48, int(base.width * 0.22))
        limite_h = max(28, int(base.height * 0.19))
        logo.thumbnail((limite_w, limite_h), Image.Resampling.LANCZOS)
        margem = max(4, int(min(base.size) * 0.025))
        pad = max(3, int(min(base.size) * 0.012))
        x = max(0, base.width - logo.width - margem - pad)
        y = margem
        # Fundo claro facilita leitura sobre miniaturas com outros simbolos.
        from PIL import ImageDraw
        draw = ImageDraw.Draw(base, "RGBA")
        draw.rounded_rectangle(
            (x-pad, y-pad, min(base.width, x+logo.width+pad), min(base.height,y+logo.height+pad)),
            radius=max(3,pad),
            fill=(255,255,255,241),
        )
        base.alpha_composite(logo, (x,y))
        buffer = BytesIO()
        base.convert("RGB").save(buffer, "PNG", optimize=True)
        return buffer.getvalue()
