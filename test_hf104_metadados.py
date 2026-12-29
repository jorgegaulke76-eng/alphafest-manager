"""HF104: dimensoes seguras e nenhuma inferencia de material/tempo."""
import io
import unittest
from zipfile import ZipFile
from catalogo.biblioteca_3d_metadados_service import analisar_geometria_3d


def arquivo_3mf(unit="millimeter"):
    xml = ('<?xml version="1.0"?><model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
           'unit="' + unit + '"><resources><object id="1" type="model"><mesh><vertices>'
           '<vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/>'
           '<vertex x="0" y="2" z="3"/></vertices><triangles>'
           '<triangle v1="0" v2="1" v3="2"/></triangles></mesh></object></resources></model>')
    out = io.BytesIO()
    with ZipFile(out, "w") as z:
        z.writestr("3D/3dmodel.model", xml)
    return out.getvalue()


class HF104Test(unittest.TestCase):
    def test_3mf_mm(self):
        dados = analisar_geometria_3d("teste.3mf", arquivo_3mf())
        self.assertEqual(dados["dimensoes_mm"], [1.0, 2.0, 3.0])
        self.assertEqual(dados["triangulos"], 1)

    def test_3mf_centimetro(self):
        dados = analisar_geometria_3d("teste.3mf", arquivo_3mf("centimeter"))
        self.assertEqual(dados["dimensoes_mm"], [10.0, 20.0, 30.0])

    def test_stl_sem_unidade(self):
        stl = (b"solid x\nfacet normal 0 0 1\nouter loop\n"
               b"vertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\n"
               b"endloop\nendfacet\nendsolid x\n")
        dados = analisar_geometria_3d("teste.stl", stl)
        self.assertEqual(dados["triangulos"], 1)
        self.assertIsNone(dados["dimensoes_mm"])
        self.assertIn("unidade", dados["observacao"])

    def test_sem_inferencia_comercial(self):
        dados = analisar_geometria_3d("teste.3mf", arquivo_3mf())
        for chave in ("preco", "custo", "material", "tempo_impressao"):
            self.assertNotIn(chave, dados)

    def test_arquivo_invalido(self):
        dados = analisar_geometria_3d("teste.3mf", b"corrompido")
        self.assertIsNone(dados["dimensoes_mm"])


if __name__ == "__main__":
    unittest.main()
