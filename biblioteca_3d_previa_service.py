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
    import numpy as np
    models = [n for n in zf.namelist() if n.lower().endswith(".model") and n.lower().startswith("3d/")]
    if not models:
        raise Previa3DError("3MF nao possui geometria de modelo.")
    mesh_name = models[0]
    if zf.getinfo(mesh_name).file_size > MAX_FILE_BYTES:
        raise Previa3DError("Modelo 3MF excede limite.")
    try:
        root = ET.fromstring(zf.read(mesh_name))
        meshes = root.findall(".//{*}mesh")
        triangles = []
        for mesh in meshes:
            verts = mesh.findall("./{*}vertices/{*}vertex")
            tris = mesh.findall("./{*}triangles/{*}triangle")
            if len(tris) + len(triangles) > MAX_TRIANGLES:
                raise Previa3DError("Modelo 3MF complexo demais.")
            xyz = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in verts]
            for t in tris:
                triangles.append([xyz[int(t.attrib[k])] for k in ("v1", "v2", "v3")])
        if not triangles:
            raise Previa3DError("3MF sem malha triangular simples; use imagem manual.")
        return np.asarray(triangles, dtype=np.float64)
    except (ET.ParseError, KeyError, IndexError, ValueError) as exc:
        if isinstance(exc, Previa3DError):
            raise
        raise Previa3DError("Geometria 3MF invalida.") from exc


def _thumbnail_embutida(zf: ZipFile):
    from PIL import Image
    thumbs = [n for n in zf.namelist() if "thumbnail" in n.lower() and n.lower().endswith((".png", ".jpg", ".jpeg"))]
    for name in thumbs:
        entry = zf.getinfo(name)
        if not 0 < entry.file_size <= MAX_THUMB_BYTES or entry.compress_size > MAX_THUMB_BYTES:
            continue
        try:
            with Image.open(BytesIO(zf.read(name))) as img:
                img.load()
                if img.width < 16 or img.height < 16:
                    continue
                img = img.convert("RGB")
                img.thumbnail((720, 720))
                out = BytesIO()
                img.save(out, "PNG", optimize=True)
                return out.getvalue()
        except (OSError, ValueError):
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
    if not dados or len(dados) > MAX_FILE_BYTES:
        raise Previa3DError("Arquivo vazio ou acima do limite de 32 MB.")
    if ext == ".stl":
        return _render_triangles(_triangulos_stl(dados))
    try:
        with ZipFile(BytesIO(dados)) as zf:
            thumb = _thumbnail_embutida(zf)
            if thumb:
                return thumb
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


def salvar_previa_automatica(nome_arquivo: str, dados: bytes, salvar_imagem=None) -> str:
    """Retorna imagem_path persistente usando a funcao existente do Manager.

    O upload manual continua disponivel quando a miniatura nao puder ser criada.
    A gravacao depende do callback de persistencia e nao acontece em importacao.
    """
    png = gerar_previa_arquivo_3d(nome_arquivo, dados)
    if salvar_imagem is None:
        from cloud_db import upload_catalog_image
        salvar_imagem = upload_catalog_image
    nome = nome_sugerido(nome_arquivo).replace(" ", "_") or "modelo_3d"
    caminho = salvar_imagem(_ImagemUpload(nome + "_previa.png", png))
    if not caminho:
        raise Previa3DError("Nao foi possivel salvar a previa. Envie a imagem manualmente.")
    return str(caminho)


def criar_upload_previa_3d(nome_arquivo: str, dados: bytes):
    """Gera o PNG como objeto compativel com o upload privado existente."""
    png = gerar_previa_arquivo_3d(nome_arquivo, dados)
    nome = nome_sugerido(nome_arquivo).replace(" ", "_") or "modelo_3d"
    return _ImagemUpload(nome + "_previa.png", png)
