"""HF126: monitorar pendencias na leitura atual da Central 3D."""
import copy
import unittest
from catalogo.catalogo_3d_central_pendencias_hf123 import central_pendencias_3d, filtrar_pendencias_3d


class TestHF126(unittest.TestCase):
    def test_recalcula_depois_da_correcao_sem_escrever_nos_dados(self):
        modelos = [{
            "id": "x", "nome": "Chaveiro", "imagem_path": "privado/x.png",
            "catalogo_comercial": {"Subcategoria": "", "Preco": ""}
        }]
        antes = copy.deepcopy(modelos)
        primeira = central_pendencias_3d(modelos, [])
        self.assertEqual(primeira[0]["Acompanhamento HF126"],
                         "Corrigir ficha e conferir sincronização")
        self.assertEqual(primeira[0]["Campos comerciais pendentes"], 3)
        self.assertEqual(modelos, antes)

        # Simula dados corrigidos numa leitura posterior. A Central nao salva.
        corrigidos = copy.deepcopy(modelos)
        corrigidos[0]["descricao"] = "Chaveiro personalizado"
        corrigidos[0]["tempo_impressao"] = "40 min"
        corrigidos[0]["catalogo_comercial"]["Subcategoria"] = "Chaveiros"
        segunda = central_pendencias_3d(corrigidos, [])
        self.assertEqual(segunda[0]["Acompanhamento HF126"],
                         "Ficha conferida; sincronização pendente")
        self.assertEqual(segunda[0]["Campos comerciais pendentes"], 0)
        self.assertEqual(segunda[0]["Preço"], "Sob consulta")

    def test_sem_pendencias_quando_selo_esta_registrado(self):
        modelo = {
            "id": "a", "nome": "Modelo", "imagem_path": "privado/a.png",
            "descricao": "Modelo personalizado", "tempo_impressao": "1 h",
            "catalogo_comercial": {"Subcategoria": "Miniaturas", "Preco": ""}
        }
        catalogo = [{
            "biblioteca_3d_id": "a", "Nome": "Modelo",
            "Categoria": "IMPRESSÃO 3D", "SeloAlphaFestHF120": True,
            "Imagens": ["https://example.org/a.png"]
        }]
        entrada = copy.deepcopy((modelo, catalogo))
        linha = central_pendencias_3d([modelo], catalogo)[0]
        self.assertEqual(linha["Acompanhamento HF126"], "Sem pendências obrigatórias")
        self.assertEqual(linha["Campos comerciais pendentes"], 0)
        self.assertEqual((modelo, catalogo), entrada)
        self.assertEqual(filtrar_pendencias_3d([linha], "Todas", "a")[0]["ID"], "a")

if __name__ == "__main__":
    unittest.main()
