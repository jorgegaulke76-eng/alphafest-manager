"""HF128: indicadores consolidados aparecem na Central de Pendencias 3D."""
import ast
from pathlib import Path
import unittest


class TestHF128(unittest.TestCase):
    def test_interface_liga_quatro_cartoes_ao_diagnostico(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        inicio = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        fim = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', inicio)
        bloco = src[inicio:fim]
        self.assertIn("indicadores_central_3d(linhas_hf123)", bloco)
        self.assertIn("st.columns(4)", bloco)
        self.assertIn("coluna_hf128.metric(rotulo_hf128, valor_hf128)", bloco)
        self.assertIn("filtrar_pendencias_3d(linhas_hf123", bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_catalog_image(", bloco)
        self.assertNotIn("upload_private_3d_file(", bloco)


if __name__ == "__main__":
    unittest.main()
