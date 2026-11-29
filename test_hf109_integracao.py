"""HF109: filtros visiveis apenas na listagem do acervo 3D."""
import ast
from pathlib import Path
import unittest

class TestHF109Integracao(unittest.TestCase):
    def test_filtros_antes_da_listagem(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index('st.markdown("### 📚 Arquivos salvos")')
        end = src.index('for _idx_b3d, modelo_b3d in enumerate(modelos_b3d[:100]):', start)
        bloco = src[start:end]
        for termo in ('biblioteca3d_filtro_formato_hf109', 'biblioteca3d_filtro_categoria_hf109',
                      'biblioteca3d_filtro_publicacao_hf109', '_b3d_filtrar_avancado('):
            self.assertIn(termo, bloco)
        self.assertNotIn('save_document(', bloco)
        self.assertIn('on_change=_b3d_ao_trocar_modelo', src)
        self.assertIn('_b3d_renderizar_simulador(st)', src)

if __name__ == "__main__":
    unittest.main()
