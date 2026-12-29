"""HF112: integração read-only no fluxo existente."""
import ast
from pathlib import Path
import unittest

class TestHF112Integracao(unittest.TestCase):
    def test_central_e_catalogo(self):
        app=Path("app.py").read_text(encoding="utf-8")
        central=Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(app); ast.parse(central)
        self.assertIn("catalogo_produtos=carregar_catalogo()", app)
        self.assertIn("catalogo_produtos: List[Dict[str, Any]] | None = None", central)
        self.assertIn("encontrar_produto_3d_exato(", central)
        area=central[central.index("# HF112: apenas atendimento real"):central.index('if item.get("conteudo_url"):', central.index("# HF112: apenas atendimento real"))]
        self.assertNotIn("salvar_atendimentos(",area)
        self.assertNotIn("_evento(",area)
        self.assertNotIn("abrir_orcamento(",area)
        self.assertIn('item.get("produto_interesse")',area)

if __name__=="__main__":
    unittest.main()
