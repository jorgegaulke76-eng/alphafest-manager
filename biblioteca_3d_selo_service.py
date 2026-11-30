"""HF116: selo comercial AlphaFest em COPIAS de visualizacao de modelos 3D.

Nao altera bytes do 3MF/STL nem a foto de origem. Creditos/licencas do
criador continuam sujeitos as respectivas condicoes e nao sao transferidos.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path


_LOGO = Path(__file__).resolve().parent / "assets" / "mascotes" / "logo_novo_alphafest.png"


def origem_automatica_3d(nome_imagem: str) -> bool:
    """Aplica somente a imagens geradas pelo fluxo de miniaturas."""
    nome = Path(str(nome_imagem or "")).name.casefold()
    return "_previa" in nome and nome.endswith((".png", ".jpg", ".jpeg", ".webp"))


def aplicar_selo_alphafest(dados: bytes, *, logo_path: str | Path | None = None) -> bytes:
    """Retorna PNG de apresentacao. Requer logo oficial; falha sem modificar origem."""
    from PIL import Image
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
        # HF116: simbolo ampliado com sangria discreta no canto superior direito.
        # Nao desenhar fundo opaco nem modificar fotos originais.
        largura_selo = max(64, int(base.width * 0.40))
        altura_selo = max(44, int(base.height * 0.36))
        margem = max(2, int(min(base.size) * 0.008))
        logo.thumbnail((largura_selo - 2*margem, altura_selo - 2*margem), Image.Resampling.LANCZOS)
        x0 = base.width - largura_selo
        y0 = 0
        # Deslocamento pequeno para o simbolo parecer nascer do canto.
        # A area externa e recortada naturalmente ao compor na imagem.
        sangria_x = max(2, int(base.width * 0.012))
        sangria_y = max(2, int(base.height * 0.012))
        x_logo = x0 + (largura_selo - logo.width)//2 + sangria_x
        y_logo = y0 + (altura_selo - logo.height)//2 - sangria_y
        base.alpha_composite(logo, (x_logo, y_logo))
        buffer = BytesIO()
        base.convert("RGB").save(buffer, "PNG", optimize=True)
        return buffer.getvalue()
