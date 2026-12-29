"""HF120: selo comercial AlphaFest em COPIAS de visualizacao de modelos 3D.

Nao altera bytes do 3MF/STL nem a foto de origem. Creditos/licencas do
criador continuam sujeitos as respectivas condicoes e nao sao transferidos.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path


_LOGO = Path(__file__).resolve().parent.parent / "assets" / "mascotes" / "logo_novo_alphafest.png"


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
        # HF118: ancorar pelo limite externo do proprio simbolo, nao pela area
        # reservada. Parte superior e direita ficam levemente fora da foto.
        x_logo = base.width - logo.width + int(base.width * 0.025)
        # HF120: subir um pouco mais no eixo Y, sem alterar escala ou posicao X.
        y_logo = -int(base.height * 0.07)
        base.alpha_composite(logo, (x_logo, y_logo))
        buffer = BytesIO()
        base.convert("RGB").save(buffer, "PNG", optimize=True)
        return buffer.getvalue()
