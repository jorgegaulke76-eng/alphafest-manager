"""HF137: separacao por causa, validacao dos IDs e navegação manual."""
import copy
import unittest
from unittest.mock import MagicMock
from catalogo.catalogo_3d_guia_hf137 import pendencias_por_tipo_hf137
from catalogo.catalogo_3d_guia_ui_hf137 import mostrar_guia_hf137


class TestHF137(unittest.TestCase):
    def test_grupos_na_ordem_da_tela_com_ids_unicos(self):
        linhas = [
            {"ID": "x", "Prioridade": "Sincronizacao e ficha", "Produto 3D": "X", "O que falta corrigir HF136": "Descrição"},
            {"ID": "y", "Prioridade": "Sincronizacao", "Produto 3D": "Y"},
            {"ID": "z", "Prioridade": "Ficha comercial", "Produto 3D": "Z"},
            {"ID": "x", "Prioridade": "Ficha comercial"},
            {"ID": "invalido", "Prioridade": "Sincronizacao"},
            {"ID": "w", "Prioridade": "Sem pendencia obrigatoria"},
            None,
        ]
        original = copy.deepcopy(linhas)
        grupos = pendencias_por_tipo_hf137(linhas, {"x": 1, "y": 1, "z": 1, "w": 1})
        self.assertEqual([x["ID"] for x in grupos["Ficha e sincronização"]], ["x"])
        self.assertEqual([x["ID"] for x in grupos["Ficha comercial"]], ["z"])
        self.assertEqual([x["ID"] for x in grupos["Sincronização"]], ["y"])
        self.assertEqual(linhas, original)

    def test_vazio_nao_navega(self):
        st = MagicMock()
        self.assertEqual(mostrar_guia_hf137(st, [], {}), "")
        st.button.assert_not_called()

    def test_navegacao_so_apos_clique(self):
        st = MagicMock()
        st.selectbox.side_effect = lambda label, options, **kw: options[0]
        st.button.return_value = False
        linhas = [{"ID": "a", "Prioridade": "Ficha comercial", "Produto 3D": "A",
                   "O que falta corrigir HF136": "Descrição pendente"}]
        self.assertEqual(mostrar_guia_hf137(st, linhas, {"a": "A"}), "a")
        st.rerun.assert_not_called()
        st.session_state = {}
        st.button.return_value = True
        mostrar_guia_hf137(st, linhas, {"a": "A"})
        self.assertEqual(st.session_state["_biblioteca3d_editar_id"], "a")
        st.rerun.assert_called_once()


if __name__ == "__main__":
    unittest.main()
