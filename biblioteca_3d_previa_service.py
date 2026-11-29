"""Gera miniaturas reais, localmente, de modelos STL e 3MF sem usar IA.

Nao publica imagens nem altera registros; o chamador decide onde persistir PNG.
Importar este modulo e barato: bibliotecas graficas so carregam ao gerar previa.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import struct
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile

MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_3MF_THUMB_SOURCE_BYTES = 128 * 1024 * 1024
MAX_TRIANGLES = 120_000
MAX_PREVIEW_TRIANGLES = 3500
MAX_THUMB_BYTES = 8 * 1024 * 1024


class Previa3DError(ValueError):
    """Arquivo invalido, muito grande ou sem geometria renderizavel."""


def nome_sugerido(nome_arquivo: str) -> str:
    """Usa a nomenclatura do arquivo como titulo sugerido, sem alterar cadastro."""
    import re
    base = Path(str(nome_arquivo or "")).stem
    return re.sub(r"[_-]+", " ", base).strip()[:180]


def _triangulos_stl(data: bytes):
    import numpy as np
    if len(data) >= 84:
        count = struct.unpack_from("<I", data, 80)[0]
        if count and count <= MAX_TRIANGLES and 84 + count * 50 == len(data):
            dt = np.dtype([("normal", "<f4", (3,)), ("vertices", "<f4", (3, 3)), ("attrs", "<u2")])
            arr = np.frombuffer(data, dtype=dt, count=count, offset=84)
            return np.array(arr["vertices"], dtype=np.float64)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Previa3DError("STL binario invalido.") from exc
    import re
    import numpy as np
    values = re.findall(r"\bvertex\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+)", text, re.I)
    if not values or len(values) % 3 or len(values) // 3 > MAX_TRIANGLES:
        raise Previa3DError("STL sem triangulos validos.")
    try:
        return np.asarray(values, dtype=np.float64).reshape(-1, 3, 3)
    except ValueError as exc:
        raise Previa3DError("Coordenadas STL invalidas.") from exc


def _triangulos_3mf(zf: ZipFile):
    """Busca malhas em todos os componentes 3MF, nao so no primeiro .model.

    Projetos de fatiadores podem guardar a montagem principal em um arquivo
    XML sem triangulos e as pecas reais em 3D/Objects/*.model.
    """
    import numpy as np
    models = [
        n for n in zf.namelist()
        if n.lower().endswith(".model") and n.lower().startswith("3d/")
    ]
    if not models:
        raise Previa3DError("3MF nao possui geometria de modelo.")
    triangles = []
    for model_name in models:
        entry = zf.getinfo(model_name)
        if entry.file_size > MAX_FILE_BYTES:
            continue
        try:
            root = ET.fromstring(zf.read(model_name))
        except ET.ParseError:
            continue
        for mesh in root.findall(".//{*}mesh"):
            verts = mesh.findall("./{*}vertices/{*}vertex")
            tris = mesh.findall("./{*}triangles/{*}triangle")
            if len(tris) + len(triangles) > MAX_TRIANGLES:
                raise Previa3DError("Modelo 3MF complexo demais.")
            try:
                xyz = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in verts]
                for tri in tris:
                    triangles.append([xyz[int(tri.attrib[k])] for k in ("v1", "v2", "v3")])
            except (KeyError, IndexError, ValueError, OverflowError) as exc:
                raise Previa3DError("Geometria 3MF invalida.") from exc
    if not triangles:
        raise Previa3DError("3MF sem malha triangular simples; use imagem manual.")
    return np.asarray(triangles, dtype=np.float64)


def _thumbnail_embutida(zf: ZipFile):
    from PIL import Image
    # Os fatiadores tambem usam nomes como Metadata/plate_1.png
    # e Metadata/preview.png. Nao tratar imagens arbitrarias como capa.
    thumbs = [
        n for n in zf.namelist()
        if n.lower().endswith((".png", ".jpg", ".jpeg"))
        and (
            "thumbnail" in n.lower()
            or (
                n.lower().startswith("metadata/")
                and Path(n).stem.lower().startswith(("plate_", "preview", "cover"))
            )
        )
    ]
    # HF105: preferir a capa geral a uma miniatura de placa isolada,
    # independentemente da ordem dos arquivos no pacote 3MF.
    def prioridade(name):
        lower = name.lower()
        stem = Path(name).stem.lower()
        if "cover" in stem or "thumbnail" in stem:
            return 0
        if "preview" in stem:
            return 1
        if stem.startswith("plate_"):
            return 2
        return 3

    for name in sorted(thumbs, key=lambda item: (prioridade(item), item.lower())):
        entry = zf.getinfo(name)
        if not 0 < entry.file_size <= MAX_THUMB_BYTES or entry.compress_size > MAX_THUMB_BYTES:
            continue
        try:
            with Image.open(BytesIO(zf.read(name))) as img:
                # Rejeitar imagens enormes mesmo se comprimidas em poucos bytes.
                if img.width * img.height > 16_000_000:
                    continue
                img.load()
                if img.width < 32 or img.height < 32:
                    continue
                img = img.convert("RGB")
                img.thumbnail((720, 720))
                out = BytesIO()
                img.save(out, "PNG", optimize=True)
                return out.getvalue()
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
    return None


def _render_triangles(vertices):
    import numpy as np
    if vertices.ndim != 3 or vertices.shape[1:] != (3, 3) or not len(vertices):
        raise Previa3DError("Malha vazia ou invalida.")
    if not np.isfinite(vertices).all():
        raise Previa3DError("Malha possui coordenadas nao finitas.")
    lo = vertices.min(axis=(0, 1))
    hi = vertices.max(axis=(0, 1))
    span = hi - lo
    if not np.any(span > 0):
        raise Previa3DError("Modelo sem dimensoes.")
    # Amostragem deterministica para evitar travamento em modelos densos.
    if len(vertices) > MAX_PREVIEW_TRIANGLES:
        indices = np.linspace(0, len(vertices) - 1, MAX_PREVIEW_TRIANGLES, dtype=int)
        vertices = vertices[indices]
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = Figure(figsize=(5, 5), dpi=144, facecolor="white")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111, projection="3d")
    ax.add_collection3d(Poly3DCollection(vertices, facecolors="#3b82ad", edgecolors="#1d4161", linewidths=0.12))
    center = (lo + hi) / 2
    radius = max(float(span.max()) * .62, .01)
    ax.set_xlim(center[0] - radius, center[0] + radius)
    ax.set_ylim(center[1] - radius, center[1] + radius)
    ax.set_zlim(center[2] - radius, center[2] + radius)
    ax.view_init(elev=24, azim=-55)
    ax.set_axis_off()
    fig.subplots_adjust(0, 0, 1, 1)
    out = BytesIO()
    fig.savefig(out, format="png", dpi=144, facecolor="white")
    fig.clear()
    return out.getvalue()


def gerar_previa_arquivo_3d(nome_arquivo: str, dados: bytes) -> bytes:
    """Retorna PNG em bytes. Em erro, a interface deve permitir upload manual."""
    ext = Path(str(nome_arquivo or "")).suffix.lower()
    if ext not in {".stl", ".3mf"}:
        raise Previa3DError("Previa automatica disponivel para STL e 3MF.")
    if not dados:
        raise Previa3DError("Arquivo vazio.")
    if ext == ".stl" and len(dados) > MAX_FILE_BYTES:
        raise Previa3DError("STL acima do limite de 32 MB; envie uma imagem manual.")
    if ext == ".3mf" and len(dados) > MAX_3MF_THUMB_SOURCE_BYTES:
        raise Previa3DError("3MF acima de 128 MB; envie uma imagem manual.")
    if ext == ".stl":
        return _render_triangles(_triangulos_stl(dados))
    try:
        with ZipFile(BytesIO(dados)) as zf:
            if len(zf.infolist()) > 2000:
                raise Previa3DError("3MF possui arquivos internos demais.")
            thumb = _thumbnail_embutida(zf)
            if thumb:
                return thumb
            if len(dados) > MAX_FILE_BYTES:
                raise Previa3DError("3MF grande sem miniatura interna; envie uma imagem manual.")
            return _render_triangles(_triangulos_3mf(zf))
    except (BadZipFile, OSError) as exc:
        raise Previa3DError("3MF invalido.") from exc


class _ImagemUpload:
    """Adaptador para aproveitar a persistencia de imagens ja existente."""
    def __init__(self, nome: str, dados: bytes):
        self.name = nome
        self.type = "image/png"
        self._dados = dados

    def getbuffer(self):
        return memoryview(self._dados)



def criar_upload_previa_3d(nome_arquivo: str, dados: bytes):
    """Gera o PNG como objeto compativel com o upload privado existente."""
    png = gerar_previa_arquivo_3d(nome_arquivo, dados)
    nome = nome_sugerido(nome_arquivo).replace(" ", "_") or "modelo_3d"
    return _ImagemUpload(nome + "_previa.png", png)
