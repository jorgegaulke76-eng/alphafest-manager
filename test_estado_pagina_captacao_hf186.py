"""HF186: testes offline do estado de pagina e integracao da UI."""
import ast
from pathlib import Path
import unittest

from estado_pagina_captacao_hf186 import ajustar_pagina_filtros_hf186


class EstadoPaginaCaptacaoHF186(unittest.TestCase):
    def test_filtro_mudou_reinicia_mesmo_se_pagina_ainda_existir(self):
        original = ("topo", "Instagram", "Todas")
        for novo in (
            ("balões", "Instagram", "Todas"),
            ("topo", "Google", "Todas"),
            ("topo", "Instagram", "Venda fechada"),
        ):
            self.assertEqual(ajustar_pagina_filtros_hf186(3, original, novo, 6), 1)

    def test_preserva_mesma_pagina_com_contexto_igual(self):
        ctx = ("topo", "Todos", "Todas")
        self.assertEqual(ajustar_pagina_filtros_hf186(3, ctx, ctx, 6), 3)
        self.assertEqual(ajustar_pagina_filtros_hf186(3, ctx, ctx, 2), 1)

    def test_estado_invalido_nao_cria_paginas(self):
        ctx = ("", "Todos", "Todas")
        for valor in (None, True, False, "3", 0, -1, 999):
            self.assertEqual(ajustar_pagina_filtros_hf186(valor, ctx, ctx, 5), 1)
        self.assertEqual(ajustar_pagina_filtros_hf186(5, None, ctx, 5), 1)
        with self.assertRaises(ValueError):
            ajustar_pagina_filtros_hf186(1, ctx, ctx, 0)

    def test_ui_ajusta_estado_antes_do_widget(self):
        fonte = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(fonte)
        trecho = fonte[fonte.index("with tab_fila:"):fonte.index("with tab_funil:")]
        self.assertIn('contexto_filtros_hf186 = (busca, canal, etapa_f)', trecho)
        self.assertIn('ajustar_pagina_filtros_hf186(', trecho)
        self.assertLess(trecho.index('ajustar_pagina_filtros_hf186('),
                        trecho.index('pagina_escolhida_hf177 = st.number_input('))
        self.assertIn('st.session_state["_hf186_contexto_captacao"] = contexto_filtros_hf186', trecho)
        self.assertIn('key="hf177_pagina_fila"', trecho)


if __name__ == "__main__":
    unittest.main()
