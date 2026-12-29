"""HF135: visualizacao read-only do progresso de revisao."""
import unittest
from unittest.mock import MagicMock
from catalogo.catalogo_3d_progresso_ui_hf135 import renderizar_progresso_revisao_3d


class TestHF135UI(unittest.TestCase):
    def test_mostra_tres_indicadores_e_barra_sem_gravar(self):
        st = MagicMock()
        st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        resumo = renderizar_progresso_revisao_3d(st, [
            {"Prioridade": "Sem pendencia obrigatoria"},
            {"Prioridade": "Sincronizacao"},
        ])
        self.assertEqual(resumo["Conferidos"], 1)
        self.assertEqual(resumo["Pendentes"], 1)
        self.assertEqual(resumo["Progresso (%)"], 50.0)
        st.progress.assert_called_once_with(0.5)
        self.assertEqual(sum(x.metric.call_count for x in st.columns.return_value), 3)

    def test_vazio(self):
        st = MagicMock()
        st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
        self.assertEqual(renderizar_progresso_revisao_3d(st, [])["Pendentes"], 0)
        st.progress.assert_called_once_with(0.0)


if __name__ == "__main__":
    unittest.main()
