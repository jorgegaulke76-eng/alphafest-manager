"""HF138: contagem unica de produtos pendentes por subcategoria."""
import copy
import unittest
from catalogo.catalogo_3d_resumo_hf138 import detalhar_resumo_subcategorias_hf138
from catalogo.catalogo_3d_central_pendencias_hf123 import resumo_pendencias_por_subcategoria_3d


class TestHF138(unittest.TestCase):
    def test_casos_combinados_sem_contagem_dupla(self):
        linhas = [
            {"ID":"a","Subcategoria":"Chaveiros", "Ficha comercial":"Revisar ficha",
             "Sincronização":"Sem vinculo oficial"},
            {"ID":"b","Subcategoria":"Chaveiros", "Ficha comercial":"Revisar ficha",
             "Sincronização":"Selo HF120 registrado"},
            {"ID":"c","Subcategoria":"Chaveiros", "Ficha comercial":"Conferida",
             "Sincronização":"Pendente de sincronizacao HF120"},
            {"ID":"d","Subcategoria":"Chaveiros", "Ficha comercial":"Conferida / sob consulta",
             "Sincronização":"Selo HF120 registrado"},
            {"ID":"e","Subcategoria":"", "Ficha comercial":"Conferida",
             "Sincronização":"Selo HF120 registrado"},
        ]
        original=copy.deepcopy(linhas)
        resumo=resumo_pendencias_por_subcategoria_3d(linhas)
        grp={x["Subcategoria"]:x for x in resumo}
        ch=grp["Chaveiros"]
        self.assertEqual(ch["Produtos"],4)
        self.assertEqual(ch["Produtos conferidos"],1)
        self.assertEqual(ch["Produtos pendentes"],3)
        self.assertEqual(ch["Conclusão (%)"],25.0)
        self.assertEqual(ch["Ficha e sincronização pendentes"],1)
        self.assertEqual(ch["Apenas ficha pendente"],1)
        self.assertEqual(ch["Apenas sincronização pendente"],1)
        self.assertEqual(grp["Sem subcategoria"]["Conclusão (%)"],100.0)
        self.assertEqual(linhas,original)

    def test_vazio_e_compatibilidade(self):
        self.assertEqual(resumo_pendencias_por_subcategoria_3d(None),[])
        self.assertEqual(detalhar_resumo_subcategorias_hf138(None,None),[])
        linhas=[{"Subcategoria":"Miniaturas","Ficha comercial":"Revisar ficha",
                "Sincronização":"Selo HF120 registrado"}]
        resumo=resumo_pendencias_por_subcategoria_3d(linhas)[0]
        self.assertEqual(resumo["Fichas incompletas"],1)
        self.assertEqual(resumo["Sincronizações pendentes"],0)
        self.assertEqual(resumo["Produtos pendentes"],1)


if __name__=="__main__":
    unittest.main()
