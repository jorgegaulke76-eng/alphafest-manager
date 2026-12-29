"""HF140: filtro por subcategoria prioritária sem escrita em produtos."""
import copy
import unittest
from unittest.mock import MagicMock

from catalogo.catalogo_3d_foco_hf140 import (
    aplicar_foco_subcategoria_hf140, subcategorias_prioritarias_hf140,
)
from catalogo.catalogo_3d_foco_ui_hf140 import mostrar_atalho_subcategoria_hf140


class TestHF140(unittest.TestCase):
    def setUp(self):
        self.resumo = [
            {"Subcategoria": "Chaveiros", "Produtos": 8, "Produtos pendentes": 5,
             "Ficha e sincronização pendentes": 2},
            {"Subcategoria": "Miniaturas", "Produtos": 3, "Produtos pendentes": 2,
             "Ficha e sincronização pendentes": 1},
            {"Subcategoria": "Suportes", "Produtos": 2, "Produtos pendentes": 0},
        ]

    def test_opcoes_somente_pendentes_e_ordenadas(self):
        self.assertEqual(
            subcategorias_prioritarias_hf140(self.resumo), ["Chaveiros", "Miniaturas"]
        )

    def test_aplica_somente_filtros_necessarios(self):
        original = copy.deepcopy(self.resumo)
        estado = {"hf123_filtro_pendencias": "Ficha comercial",
                  "hf123_busca_pendencias": "termo",
                  "hf129_apenas_fichas_incompletas": True,
                  "outro_campo": 77}
        self.assertTrue(aplicar_foco_subcategoria_hf140(estado, "Chaveiros", self.resumo))
        self.assertEqual(estado["hf132_subcategoria_pendencias"], "Chaveiros")
        self.assertEqual(estado["hf123_filtro_pendencias"], "Todas")
        self.assertEqual(estado["hf123_busca_pendencias"], "")
        self.assertFalse(estado["hf129_apenas_fichas_incompletas"])
        self.assertEqual(estado["outro_campo"], 77)
        self.assertEqual(self.resumo, original)

    def test_invalida_nao_altera_estado(self):
        estado = {"x": 1}
        self.assertFalse(aplicar_foco_subcategoria_hf140(estado, "Suportes", self.resumo))
        self.assertFalse(aplicar_foco_subcategoria_hf140(estado, "Desconhecida", self.resumo))
        self.assertEqual(estado, {"x": 1})

    def test_sem_click_nao_avanca(self):
        st = MagicMock()
        st.selectbox.return_value = "Chaveiros"
        st.button.return_value = False
        st.session_state = {}
        self.assertFalse(mostrar_atalho_subcategoria_hf140(st, self.resumo))
        st.rerun.assert_not_called()
        self.assertEqual(st.session_state, {})

    def test_click_configura_filtros_e_rerun(self):
        st = MagicMock()
        st.selectbox.return_value = "Chaveiros"
        st.button.return_value = True
        st.session_state = {}
        self.assertTrue(mostrar_atalho_subcategoria_hf140(st, self.resumo))
        self.assertEqual(st.session_state["hf132_subcategoria_pendencias"], "Chaveiros")
        st.rerun.assert_called_once()

    def test_sem_pendencias_nao_renderiza_controles(self):
        st = MagicMock()
        self.assertFalse(mostrar_atalho_subcategoria_hf140(st, []))
        st.button.assert_not_called()


if __name__ == "__main__":
    unittest.main()
