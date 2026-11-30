"""HF110: integração do painel sem persistência."""
import ast
from pathlib import Path
import unittest

class TestIntegracaoHF110(unittest.TestCase):
    def test_painel_na_secao_3d(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index('with st.expander("📋 Conferência comercial dos modelos 3D"')
        end = src.index('st.markdown("### 📚 Arquivos salvos")', start)
        area = src[start:end]
        self.assertIn('_b3d_resumir_prontidao(biblioteca_b3d)', area)
        for action in ('save_document(', 'salvar_catalogo(', 'upload_private_3d_file(', 'create_atendimento('):
            self.assertNotIn(action, area)
        self.assertIn('_b3d_renderizar_simulador(st)', src)
        self.assertIn('biblioteca3d_filtro_formato_hf109', src)

if __name__ == "__main__":
    unittest.main()
