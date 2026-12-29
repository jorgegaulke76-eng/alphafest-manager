"""HF107: interface continua separada do banco e usa o servico existente."""
import ast
from pathlib import Path
import unittest

class TestHF107(unittest.TestCase):
    def test_interface_sem_persistencia(self):
        texto = (Path(__file__).parent / "catalogo" / "catalogo/biblioteca_3d_simulador_ui.py").read_text(encoding="utf-8")
        ast.parse(texto)
        for proibido in ("save_document(", "upload_private", "cloud_db", "supabase", "update_product("):
            self.assertNotIn(proibido, texto)
        self.assertIn("simular_custo_3d(", texto)
        self.assertIn('st.form("hf107_simulador_custo_3d")', texto)

    def test_formatacao(self):
        from decimal import Decimal
        from catalogo.biblioteca_3d_simulador_ui import _moeda
        self.assertEqual(_moeda(Decimal("1234.50")), "R$ 1.234,50")

if __name__ == "__main__":
    unittest.main()
