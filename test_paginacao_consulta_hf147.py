"""HF147: testes isolados da paginacao e integracao Streamlit."""
import ast
from pathlib import Path
import unittest

from paginacao_consulta_hf147 import ajustar_pagina_consulta


class PaginacaoHF147(unittest.TestCase):
    def test_mudar_categoria_reinicia_pagina(self):
        self.assertEqual(ajustar_pagina_consulta(5, ("alta", ""), ("urgente", ""), 9), 1)

    def test_mudar_busca_reinicia_pagina(self):
        self.assertEqual(ajustar_pagina_consulta(3, ("alta", "abc"), ("alta", "xyz"), 4), 1)

    def test_mesmo_contexto_preserva_pagina(self):
        self.assertEqual(ajustar_pagina_consulta(3, ("alta", "abc"), ("alta", "abc"), 5), 3)

    def test_resultado_encolheu_limita_pagina(self):
        self.assertEqual(ajustar_pagina_consulta(8, ("normal", ""), ("normal", ""), 2), 2)

    def test_valores_invalidos_sao_seguros(self):
        self.assertEqual(ajustar_pagina_consulta(None, None, None, 0), 1)
        self.assertEqual(ajustar_pagina_consulta("invalida", "x", "x", "invalido"), 1)

    def test_integracao_antes_de_criar_widget(self):
        source = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(source)
        start = source.index("contexto_hf147 = ")
        adjustment = source.index('st.session_state["hf145_pagina_consulta"] = ajustar_pagina_consulta', start)
        widget = source.index("pagina_hf145 = st.number_input(", adjustment)
        self.assertLess(adjustment, widget)
        self.assertIn('st.session_state["_hf147_contexto_consulta"] = contexto_hf147', source)


if __name__ == "__main__":
    unittest.main()
