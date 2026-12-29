"""Testes sinteticos e sem acesso a clientes para previa do Catalogo 3D."""
from io import BytesIO
import struct
import unittest
from zipfile import ZipFile, ZIP_DEFLATED

from catalogo.biblioteca_3d_previa_service import gerar_previa_arquivo_3d, nome_sugerido, Previa3DError


def stl_binario():
    header = b"Exemplo" + b" " * (80 - len("Exemplo"))
    vertices = struct.pack("<12fH", 0, 0, 1, 0, 0, 0, 10, 0, 0, 0, 10, 0, 0)
    return header + struct.pack("<I", 1) + vertices


def stl_ascii():
    return b"solid exemplo\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 10 0 0\nvertex 0 10 0\nendloop\nendfacet\nendsolid exemplo"


def arquivo_3mf(*, thumbnail=False):
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as zf:
        xml = ('<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
               '<resources><object id="1" type="model"><mesh><vertices>'
               '<vertex x="0" y="0" z="0"/><vertex x="10" y="0" z="0"/>'
               '<vertex x="0" y="10" z="0"/></vertices><triangles>'
               '<triangle v1="0" v2="1" v3="2"/></triangles></mesh></object>'
               '</resources></model>')
        zf.writestr("3D/3dmodel.model", xml)
        if thumbnail:
            from PIL import Image
            image = Image.new("RGB", (96, 96), "blue")
            thumb = BytesIO()
            image.save(thumb, "PNG")
            zf.writestr("Metadata/thumbnail.png", thumb.getvalue())
    return out.getvalue()


class Previa3DTests(unittest.TestCase):
    def test_nomenclatura_sem_extensao(self):
        self.assertEqual(nome_sugerido("suporte_celular-articulado.3mf"), "suporte celular articulado")

    def test_stl_binario_e_ascii_geram_png(self):
        for nome, blob in [("modelo.stl", stl_binario()), ("modelo.STL", stl_ascii())]:
            with self.subTest(nome=nome):
                png = gerar_previa_arquivo_3d(nome, blob)
                self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_3mf_com_e_sem_thumbnail(self):
        for flag in (True, False):
            with self.subTest(thumb=flag):
                png = gerar_previa_arquivo_3d("modelo.3mf", arquivo_3mf(thumbnail=flag))
                self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_adaptador_privado_e_integracao_da_tela(self):
        from catalogo.biblioteca_3d_previa_service import criar_upload_previa_3d
        up = criar_upload_previa_3d("peça_especial.stl", stl_binario())
        self.assertTrue(bytes(up.getbuffer()).startswith(b"\x89PNG"))
        self.assertEqual(up.type, "image/png")
        from pathlib import Path
        codigo = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        self.assertIn("imagem_para_upload_b3d = _b3d_criar_upload_previa(", codigo)
        self.assertIn("imagem_path_b3d = upload_private_3d_file(", codigo)
        self.assertIn("imagem_para_upload_b3d,", codigo)
        self.assertIn("nome=nome_final_b3d,", codigo)

    def test_3mf_rejeita_excesso_de_entradas(self):
        data = BytesIO()
        with ZipFile(data, "w", ZIP_DEFLATED) as zf:
            for i in range(2001):
                zf.writestr(f"aux/{i}.txt", "x")
        with self.assertRaisesRegex(Previa3DError, "arquivos internos demais"):
            gerar_previa_arquivo_3d("modelo.3mf", data.getvalue())

    def test_nao_utiliza_upload_publico(self):
        import catalogo.biblioteca_3d_previa_service as previa
        self.assertFalse(hasattr(previa, "salvar_previa_automatica"))
        from pathlib import Path
        codigo = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        self.assertIn("imagem_path_b3d = upload_private_3d_file(", codigo)

    def test_3mf_maior_que_limite_de_malha_utiliza_thumbnail(self):
        # Simula limite pequeno para validar o desvio sem criar arquivo gigante.
        from unittest.mock import patch
        import catalogo.biblioteca_3d_previa_service as previa
        arquivo = arquivo_3mf(thumbnail=True)
        self.assertGreater(len(arquivo), 100)
        with patch.object(previa, "MAX_FILE_BYTES", 100):
            resultado = previa.gerar_previa_arquivo_3d("grande.3mf", arquivo)
        self.assertTrue(resultado.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_3mf_grande_sem_thumbnail_pede_imagem_manual(self):
        from unittest.mock import patch
        import catalogo.biblioteca_3d_previa_service as previa
        arquivo = arquivo_3mf(thumbnail=False)
        with patch.object(previa, "MAX_FILE_BYTES", 100):
            with self.assertRaisesRegex(Previa3DError, "sem miniatura interna"):
                previa.gerar_previa_arquivo_3d("grande.3mf", arquivo)

    def test_stl_grande_continua_limitado(self):
        from unittest.mock import patch
        import catalogo.biblioteca_3d_previa_service as previa
        with patch.object(previa, "MAX_FILE_BYTES", 100):
            with self.assertRaisesRegex(Previa3DError, "STL acima do limite"):
                previa.gerar_previa_arquivo_3d("grande.stl", stl_binario())

    def test_arquivos_inadequados_exigem_envio_manual(self):
        for nome, blob in [("modelo.step", b"x"), ("modelo.3mf", b"nao zip"), ("modelo.stl", b"x"), ("modelo.stl", b"x" * (32 * 1024 * 1024 + 1))]:
            with self.subTest(nome=nome):
                with self.assertRaises(Previa3DError):
                    gerar_previa_arquivo_3d(nome, blob)


if __name__ == "__main__":
    unittest.main()
