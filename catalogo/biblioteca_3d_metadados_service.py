"""HF104: leitura local e conservadora de dimensoes geometrica STL/3MF.

Este modulo nao grava nada no banco e nao infere custo, tempo ou material.
O tamanho e em milimetros apenas quando a unidade do arquivo e conhecida.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import math
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile

from catalogo.biblioteca_3d_previa_service import (
    MAX_FILE_BYTES, MAX_TRIANGLES, MAX_3MF_THUMB_SOURCE_BYTES,
    Previa3DError, _triangulos_stl, _triangulos_3mf,
)

# 3MF e expresso em mm por padrao, mas tambem admite outras unidades.
_FATOR_MM = {"micron": 0.001, "millimeter": 1.0, "centimeter": 10.0,
             "inch": 25.4, "foot": 304.8, "meter": 1000.0}


def _unidades_3mf(zf: ZipFile) -> float | None:
    unidades = set()
    modelos = [n for n in zf.namelist()
               if n.lower().startswith("3d/") and n.lower().endswith(".model")]
    if not modelos:
        return None
    for nome in modelos:
        info = zf.getinfo(nome)
        if info.file_size > MAX_FILE_BYTES:
            return None
        try:
            raiz = ET.fromstring(zf.read(nome))
        except ET.ParseError:
            return None
        unidades.add(raiz.attrib.get("unit", "millimeter").casefold())
    if len(unidades) != 1:
        return None
    return _FATOR_MM.get(unidades.pop())


def analisar_geometria_3d(nome_arquivo: str, dados: bytes) -> dict:
    """Retorna informacoes verificaveis, ou o motivo da indisponibilidade.

    STL nao possui unidade padronizada: nunca exibe dimensoes como mm sem
    confirmacao externa. 3MF com unidade explicita/padrao permite mm.
    """
    ext = Path(str(nome_arquivo or "")).suffix.lower()
    resultado = {"formato": ext.lstrip("."), "dimensoes_mm": None,
                 "triangulos": None, "observacao": ""}
    if ext not in (".stl", ".3mf"):
        resultado["observacao"] = "Formato sem leitura geometrica automatica."
        return resultado
    if not dados:
        resultado["observacao"] = "Arquivo vazio."
        return resultado
    limite = MAX_FILE_BYTES if ext == ".stl" else MAX_3MF_THUMB_SOURCE_BYTES
    if len(dados) > limite:
        resultado["observacao"] = "Arquivo grande demais para analise local segura."
        return resultado
    try:
        if ext == ".stl":
            vertices = _triangulos_stl(dados)
            fator = None
        else:
            with ZipFile(BytesIO(dados)) as zf:
                if len(zf.infolist()) > 2000:
                    raise Previa3DError("3MF com entradas demais.")
                fator = _unidades_3mf(zf)
                if fator is None:
                    raise Previa3DError("Unidades 3MF desconhecidas ou divergentes.")
                vertices = _triangulos_3mf(zf)
        import numpy as np
        if not len(vertices) or not np.isfinite(vertices).all():
            raise Previa3DError("Geometria invalida.")
        resultado["triangulos"] = int(len(vertices))
        lo = vertices.min(axis=(0, 1))
        hi = vertices.max(axis=(0, 1))
        spans = [float(v) for v in (hi - lo)]
        if not all(math.isfinite(v) and v >= 0 for v in spans):
            raise Previa3DError("Dimensoes invalidas.")
        if fator is not None:
            resultado["dimensoes_mm"] = [round(v * fator, 2) for v in spans]
        else:
            resultado["observacao"] = "STL nao informa unidade; confirme a escala no fatiador."
    except (Previa3DError, BadZipFile, OSError, ValueError, OverflowError, IndexError, KeyError) as exc:
        resultado["observacao"] = f"Geometria indisponivel: {str(exc)[:160]}"
    return resultado
