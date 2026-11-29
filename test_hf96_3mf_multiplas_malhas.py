"""HF96: miniaturas de projetos 3MF com partes em arquivos internos separados."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import unittest

from biblioteca_3d_previa_service import gerar_previa_arquivo_3d, Previa3DError


def _mesh_xml():
    return (
        '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        '<resources><object id="1" type="model"><mesh><vertices>'
        '<vertex x="0" y="0" z="0"/><vertex x="10" y="0" z="0"/>'
        '<vertex x="0" y="10" z="0"/></vertices><triangles>'
        '<triangle v1="0" v2="1" v3="2"/></triangles></mesh></object>'
        '</resources></model>'
    )


def _zip(entries):
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as zf:
        for name, payload in entries.items():
            zf.writestr(name, payload)
    return out.getvalue()


class TestHF96MultiplosModelos(unittest.TestCase):
    def test_malha_em_objects_apos_modelo_vazio(self):
        data = _zip({
            "3D/3dmodel.model": '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
            "3D/Objects/peca.model": _mesh_xml(),
        })
        png = gerar_previa_arquivo_3d("chaveiro.3mf", data)
        self.assertTrue(png.startswith(b"\\x89PNG\\r\\n\\x1a\\n"))

    def test_miniatura_plate_sem_geometria_simples(self):
        from PIL import Image
        image = BytesIO()
        Image.new("RGB", (96, 96), "blue").save(image, format="PNG")
        data = _zip({
            "3D/3dmodel.model": '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
            "Metadata/plate_1.png": image.getvalue(),
        })
        png = gerar_previa_arquivo_3d("chaveiro.3mf", data)
        self.assertTrue(png.startswith(b"\\x89PNG\\r\\n\\x1a\\n"))

    def test_nao_usa_imagens_aleatorias_como_capa(self):
        from PIL import Image
        image = BytesIO()
        Image.new("RGB", (96, 96), "blue").save(image, format="PNG")
        data = _zip({"Metadata/config.png": image.getvalue()})
        with self.assertRaises(Previa3DError):
            gerar_previa_arquivo_3d("chaveiro.3mf", data)


if __name__ == "__main__":
    unittest.main()
