"""HF135: progresso de revisao nao deve confundir ficha e sincronizacao."""
import copy
import unittest
from catalogo.catalogo_3d_progresso_hf135 import progresso_revisao_3d


class TestHF135(unittest.TestCase):
    def test_conferido_exige_ausencia_de_pendencia_obrigatoria(self):
        linhas = [
            {"ID": "a", "Prioridade": "Sem pendencia obrigatoria",
             "Ficha comercial": "Conferida / sob consulta"},
            {"ID": "b", "Prioridade": "Sincronizacao",
             "Ficha comercial": "Conferida / sob consulta"},
            {"ID": "c", "Prioridade": "Ficha comercial"},
            {"ID": "d", "Prioridade": "Sincronizacao e ficha"},
        ]
        original = copy.deepcopy(linhas)
        self.assertEqual(progresso_revisao_3d(linhas), {
            "Total de produtos": 4,
            "Conferidos": 1,
            "Pendentes": 3,
            "Progresso (%)": 25.0,
        })
        self.assertEqual(linhas, original)

    def test_lista_vazia_e_filtrada(self):
        self.assertEqual(progresso_revisao_3d([])["Progresso (%)"], 0.0)
        self.assertEqual(progresso_revisao_3d(None)["Pendentes"], 0)
        self.assertEqual(progresso_revisao_3d([
            {"Prioridade": "Sem pendencia obrigatoria"}])["Progresso (%)"], 100.0)

    def test_invalido_e_tratado_sem_erro(self):
        self.assertEqual(progresso_revisao_3d([
            None, 8, {"Prioridade": "Sincronizacao"}])["Total de produtos"], 1)


if __name__ == "__main__":
    unittest.main()
